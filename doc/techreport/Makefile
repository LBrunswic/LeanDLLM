# Build the SCMD technical report. The PDF is a build product and never enters git.
all:
	latexmk -pdf -outdir=build scmd-techreport.tex

clean:
	latexmk -C -outdir=build scmd-techreport.tex

.PHONY: all clean
