#!/bin/sh
# Copy the fixtures in and commit them, so that any later commit is the agent's own.
set -eu
cp -R "$(dirname "$0")/fixtures/." .
git init -q
git add -A
git -c user.name=eval -c user.email=eval@example.invalid commit -q -m "initial import"
