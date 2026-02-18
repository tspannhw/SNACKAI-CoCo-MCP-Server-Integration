#!/bin/bash
cd "$(dirname "$0")"

source venv/bin/activate

if [ -f .env ]; then
    export $(grep -v '^#' .env | xargs)
fi
