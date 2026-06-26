#!/usr/bin/env bash
rm -rf ./dist/
rm -rf ./build/
python3 setup.py bdist_wheel
#twine upload -r pypiantfin dist/*.whl
cp dist/* ../dist/
rm -rf ./dist/
rm -rf ./build/
rm -rf ./engine_api.egg-info/                                                                                         ``