#!/usr/bin/env bash
rm -rf ./dist/
rm -rf ./build/
python3 setup3.py bdist_wheel
#twine upload -r pypiantfin dist/*.whl
cp dist/* ../dist/
rm -rf ./engine_core.egg-info
rm -rf ./dist/
rm -rf ./build/
