.PHONY: all fetch source style seeds hint build screenshot install clean

all: fetch source style seeds build screenshot

fetch:
	PYTHONPATH=src python3 -m greenmystery.cli fetch

source: fetch
	PYTHONPATH=src python3 -m greenmystery.cli source

style: source
	PYTHONPATH=src python3 -m greenmystery.cli style

seeds: style
	PYTHONPATH=src python3 -m greenmystery.cli seeds

hint: style
	PYTHONPATH=src python3 -m greenmystery.cli hint --blocks 4

build: hint
	PYTHONPATH=src python3 -m greenmystery.cli build

screenshot: build
	PYTHONPATH=src python3 -m greenmystery.cli screenshot

install: build
	PYTHONPATH=src python3 -m greenmystery.cli install --alias

clean:
	rm -rf run dist/screens dist/GreenMysteryMonoTC-* cache/styled.ttf cache/hinted.ttf cache/noto-tc-source-*.ttf
