# Everything runs from the repository root; no install required.
export PYTHONPATH := reference

.PHONY: test verify bench clean

test:
	cd reference && python3 -m pytest -q

verify:
	python3 -m causal --quiet digest
	python3 -m causal --quiet init --out /tmp/chain.json
	python3 -m causal --quiet verify --chain /tmp/chain.json

bench:
	python3 -m causal --quiet bench --out benchmarks/reports

clean:
	rm -rf /tmp/chain.json reference/.pytest_cache
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
