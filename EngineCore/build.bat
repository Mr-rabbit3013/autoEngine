@echo off
:: 删除dist目录
rd /s /q .\dist\
:: 删除build目录
rd /s /q .\build\
:: 构建Python的wheel包
python setup.py bdist_wheel
:: 取消注释以下行来上传到PyPI
:: twine upload -r pypiantfin dist\*.whl
:: 复制dist目录下的所有文件到上级目录的dist文件夹
xcopy /y .\dist\* ..\dist\
:: 再次删除dist目录
rd /s /q .\dist\
:: 再次删除build目录
rd /s /q .\build\