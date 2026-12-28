#!/usr/bin/env bash
# Skriver uv-versionen från Dockerfilens FROM-rad till $GITHUB_OUTPUT
# (version=X.Y.Z), så att setup-uv i CI kör samma uv som imagen byggs med.
#
# Dockerfilen är den enda platsen där versionen står: Dependabots docker-post
# bumpar den raden, och CI följer med. Utan det tog setup-uv senaste uv, och
# CI kunde bli grönt med en uv som produktionsbygget inte har.
#
# Hittas ingen version, eller fler än en, failar steget. Ett tomt värde vore
# värre: då tar setup-uv tyst senaste uv igen.
set -euo pipefail

version=$(sed -n 's|^FROM ghcr\.io/astral-sh/uv:\([0-9][0-9.]*\)@sha256:.*|\1|p' Dockerfile)

if [[ ! $version =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
  echo "::error file=Dockerfile::Hittar inte exakt en rad 'FROM ghcr.io/astral-sh/uv:X.Y.Z@sha256:…' i Dockerfile. Rätta raden eller .github/scripts/uv_version.sh."
  exit 1
fi

echo "version=$version" >> "$GITHUB_OUTPUT"
echo "uv $version (från Dockerfile)"
