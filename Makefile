.PHONY: all fetch source style seeds hint build screenshot install clean

all: fetch source style seeds build screenshot

fetch:
	PYTHONPATH=src python3 -m qingjian.cli fetch

source: fetch
	PYTHONPATH=src python3 -m qingjian.cli source

style: source
	PYTHONPATH=src python3 -m qingjian.cli style

seeds: style
	PYTHONPATH=src python3 -m qingjian.cli seeds

hint: style
	PYTHONPATH=src python3 -m qingjian.cli hint --blocks 4

build: hint
	PYTHONPATH=src python3 -m qingjian.cli build

screenshot: build
	PYTHONPATH=src python3 -m qingjian.cli screenshot

install: build
	PYTHONPATH=src python3 -m qingjian.cli install --alias

clean:
	rm -rf run dist/screens dist/QingJianMonoTC-* cache/styled.ttf cache/hinted.ttf cache/noto-tc-source-*.ttf
