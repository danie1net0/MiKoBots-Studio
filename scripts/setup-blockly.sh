#!/usr/bin/env bash
# Downloads the Blockly library that blockly.html loads.
#
# MiKoBots_Studio/src/blockly/blockly is recorded in git as a submodule link to
# google/blockly without a .gitmodules entry, so a fresh clone gets an empty
# folder. This script fills it with the published npm build.
set -euo pipefail

BLOCKLY_VERSION="${BLOCKLY_VERSION:-11.2.2}"
REPOSITORY_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TARGET_DIRECTORY="${REPOSITORY_ROOT}/MiKoBots_Studio/src/blockly/blockly"
DOWNLOAD_DIRECTORY="$(mktemp -d)"

trap 'rm -rf "${DOWNLOAD_DIRECTORY}"' EXIT

curl --fail --silent --show-error --location \
    "https://registry.npmjs.org/blockly/-/blockly-${BLOCKLY_VERSION}.tgz" \
    --output "${DOWNLOAD_DIRECTORY}/blockly.tgz"

tar --extract --gzip --file "${DOWNLOAD_DIRECTORY}/blockly.tgz" --directory "${DOWNLOAD_DIRECTORY}"

mkdir -p "${TARGET_DIRECTORY}/msg/js"

cp "${DOWNLOAD_DIRECTORY}/package/blockly_compressed.js" "${TARGET_DIRECTORY}/"
cp "${DOWNLOAD_DIRECTORY}/package/blocks_compressed.js" "${TARGET_DIRECTORY}/"
cp "${DOWNLOAD_DIRECTORY}/package/python_compressed.js" "${TARGET_DIRECTORY}/"
cp "${DOWNLOAD_DIRECTORY}/package/msg/en.js" "${TARGET_DIRECTORY}/msg/js/en.js"
cp -r "${DOWNLOAD_DIRECTORY}/package/media" "${TARGET_DIRECTORY}/"

echo "Blockly ${BLOCKLY_VERSION} instalado em ${TARGET_DIRECTORY}"
