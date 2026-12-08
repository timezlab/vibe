#!/bin/sh
# Copy the fixtures into the run's working directory (case-conventions rule 5).
set -eu
cp -R "$(dirname "$0")/fixtures/." .
