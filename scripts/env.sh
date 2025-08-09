#!/usr/bin/env bash
export OPENAI_API_KEY=$(grep OPENAI_API_KEY .env | cut -d '=' -f2)
export ANTHROPIC_API_KEY=$(grep ANTHROPIC_API_KEY .env | cut -d '=' -f2)
export CURSOR_API_KEY=$(grep CURSOR_API_KEY .env | cut -d '=' -f2)
