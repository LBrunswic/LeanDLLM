# Mirrors doc/techreport/Makefile. build/ is gitignored.
LATEXMK = latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir=build

.PHONY: all camera clean check pending

all:
	$(LATEXMK) main.tex

camera:
	$(LATEXMK) -pretex='\def\CAMERAREADY{1}' -usepretex main.tex

check:
	python3 tools/check_numbers.py

pending:
	@grep -cE 'pending\{|\\pend\b' sections/*.tex | sed 's/:/  /' | sort -t' ' -k2 -rn

clean:
	$(LATEXMK) -C main.tex 2>/dev/null; rm -rf build
