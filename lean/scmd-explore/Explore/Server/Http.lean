import Std.Http
import Lean.Data.Json
import Explore.Api.Json

/-! # Explore.Server.Http — the request/response layer over `Std.Http.Server`

`Req` is what a route sees (method, decoded path segments, query, body bytes); `Resp` is what it answers
(JSON with a status, or bytes with a content type). `toResponse` builds the `Std.Http` response;
`serveStatic` answers `GET /` and `GET /static/*` from the web directory (with a content type by extension,
`index.html` for `/`, and `..` refused). Routes run blocking `IO` (file reads, child processes); the
heavy ones are moved onto a dedicated thread by `blocking`, so a slow verification never starves the
async worker pool the accept loop runs on. -/

open Lean Std Http Async

namespace Explore.Server

structure Req where
  method : String
  segs : Array String
  query : URI.Query
  body : ByteArray
  raw : String := ""
  /-- the body exceeded `maxBody`: a route must answer 413 rather than parse a truncated body. -/
  overBody : Bool := false

def Req.q? (r : Req) (k : String) : Option String :=
  match r.query.get k with
  | some s => if s.isEmpty then none else some s
  | none => none

def Req.qD (r : Req) (k d : String) : String := (r.q? k).getD d

def Req.qNat? (r : Req) (k : String) : Option Nat := (r.q? k).bind (·.trimAscii.toString.toNat?)

def Req.qNatD (r : Req) (k : String) (d : Nat) : Nat := (r.qNat? k).getD d

/-- The body as JSON (`{}` for an empty body). -/
def Req.json (r : Req) : Except String Json := do
  let s ← match String.fromUTF8? r.body with
    | some s => pure s
    | none => throw "body is not UTF-8"
  if s.trimAscii.isEmpty then return Json.mkObj [] else Json.parse s

inductive Resp
  | json (status : Nat) (j : Json)
  | bytes (status : Nat) (ctype : String) (b : ByteArray) (cache : Bool := false)

def Resp.ok (j : Json) : Resp := .json 200 j
def Resp.err (status : Nat) (msg : String) : Resp := .json status (Explore.Api.errJ msg)

def Resp.status : Resp → Nat
  | .json s _ => s
  | .bytes s _ _ _ => s

/-- A content type by file extension. -/
def contentTypeOf (p : String) : String :=
  let ext := ((p.splitOn ".").getLast?.getD "").toLower
  match ext with
  | "html" | "htm" => "text/html; charset=utf-8"
  | "js" | "mjs" => "text/javascript; charset=utf-8"
  | "css" => "text/css; charset=utf-8"
  | "json" | "map" => "application/json"
  | "svg" => "image/svg+xml"
  | "png" => "image/png"
  | "jpg" | "jpeg" => "image/jpeg"
  | "gif" => "image/gif"
  | "ico" => "image/x-icon"
  | "woff" => "font/woff"
  | "woff2" => "font/woff2"
  | "ttf" => "font/ttf"
  | "txt" | "md" | "lean" | "log" => "text/plain; charset=utf-8"
  | "wasm" => "application/wasm"
  | _ => "application/octet-stream"

/-- A static path segment is safe only if, AFTER percent-decoding, it is a plain file-name component:
non-empty, made of `[A-Za-z0-9._-]`, and not starting with `.` (so no `..`, no hidden files, and no `/` or
`\` smuggled in as `%2f`/`%5c`). An allowlist, not a blocklist: the attack round read `/etc/hostname`
through `..%2f` because the old check only refused a segment *equal* to `..`. -/
def safeSegment (s : String) : Bool :=
  !s.isEmpty && !s.startsWith "." &&
    s.all (fun ch => ch.isAlphanum || ch == '.' || ch == '_' || ch == '-')

/-- Static files: `/` ↦ `index.html`, `/static/<p>` ↦ `<web>/<p>` (also `<web>/static/<p>` when it exists),
any other non-API path ↦ `<web>/<path>` if it is a file. Every segment must pass `safeSegment`, and the
canonical path must stay inside the canonical web directory. -/
def serveStatic (web : System.FilePath) (segs : Array String) : IO Resp := do
  unless segs.all safeSegment do
    return .err 400 "bad path"
  -- Second, independent layer: the canonical path must stay inside the canonical web directory.
  let webReal ← IO.FS.realPath web
  let inside (p : System.FilePath) : IO Bool := do
    let r ← IO.FS.realPath p
    pure ((webReal.toString ++ "/").isPrefixOf r.toString)
  let rel : List String :=
    if segs.isEmpty then ["index.html"]
    else if segs[0]! == "static" then (segs.toList.drop 1)
    else segs.toList
  let rel := if rel.isEmpty then ["index.html"] else rel
  let cands : List System.FilePath :=
    let p := rel.foldl (fun (acc : System.FilePath) (s : String) => acc / s) web
    let p2 := rel.foldl (fun (acc : System.FilePath) (s : String) => acc / s) (web / "static")
    [p, p2, p / "index.html"]
  for c in cands do
    -- Nested `if`s, not `&&`: `do` lifts every `(← …)` before the test, and `realPath` throws on a
    -- missing file.
    if (← c.pathExists) then
      if !(← c.isDir) then
        if (← inside c) then
          let b ← IO.FS.readBinFile c
          return .bytes 200 (contentTypeOf c.toString) b
  return .err 404 s!"no such file: /{"/".intercalate segs.toList}"

/-- Build the `Std.Http` response. -/
def toResponse (r : Resp) : Async (Response Body.Any) := do
  let st := (Status.ofCode none r.status.toUInt16).getD .internalServerError
  let b := (Response.new.status st).header! "Access-Control-Allow-Origin" "*"
  match r with
  | .json _ j =>
    let resp ← (b.header! "Cache-Control" "no-store").json j.compress
    pure resp
  | .bytes _ ct bs cache =>
    let b := b.header! "Content-Type" ct
    let b := if cache then b.header! "Cache-Control" "max-age=300" else b.header! "Cache-Control" "no-cache"
    let resp ← b.fromBytes bs
    pure resp

/-- Run a blocking `IO` action on a dedicated thread and await it. -/
def blocking {α : Type} (act : IO α) : Async α := do
  let t ← IO.asTask act Task.Priority.dedicated
  match ← Async.ofTask t with
  | .ok a => pure a
  | .error e => throw e

/-- Read a `Std.Http` request into a `Req` (body capped at `maxBody` bytes). A body over the cap sets
`overBody` (so the route answers 413) instead of letting `readAll` throw up to the framework, which
returned a 500 with an empty body. -/
def readReq (request : Request Body.Stream) (maxBody : Nat := 8 * 1024 * 1024) : ContextAsync Req := do
  let segs := request.line.uri.path.toDecodedSegments.filter (· != "")
  let method := toString request.line.method
  if method == "GET" || method == "HEAD" then
    return { method, segs, query := request.line.uri.query, body := ByteArray.empty, raw := toString request.line.uri }
  let r ← tryCatch
      (do let body ← Body.Stream.readAll request.body (some maxBody.toUInt64); pure (Except.ok body))
      (fun _ => pure (Except.error ()))
  match r with
  | .ok body =>
    if body.size > maxBody then
      return { method, segs, query := request.line.uri.query, body := ByteArray.empty, raw := toString request.line.uri, overBody := true }
    return { method, segs, query := request.line.uri.query, body, raw := toString request.line.uri }
  | .error _ =>
    return { method, segs, query := request.line.uri.query, body := ByteArray.empty, raw := toString request.line.uri, overBody := true }

end Explore.Server
