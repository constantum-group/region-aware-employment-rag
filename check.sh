#!/usr/bin/env bash
set -uo pipefail

usage() {
	echo "usage: ./check.sh [unit|model|sim|all]" >&2
	exit 2
}

[ $# -eq 1 ] || usage
case "$1" in
	unit) markers="not model and not sim" ;;
	model) markers="model" ;;
	sim) markers="sim" ;;
	all) markers="" ;;
	*) usage ;;
esac

mkdir -p test-results
result="test-results/$1-$(date -u +%Y%m%dT%H%M%SZ).txt"
{ make lint && make test PYTEST_ARGS="${markers:+-m '$markers'}"; } 2>&1 | tee "$result"
status=${PIPESTATUS[0]}
echo "check.sh $1: exit code $status, result in $result" | tee -a "$result"
exit "$status"
