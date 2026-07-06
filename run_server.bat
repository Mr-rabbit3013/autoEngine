@echo off

:: 文件服务器
start cmd /k "activate engine_env && cd C:\zyc_work\gitlab_code\AutoTestRPAServer\tests && python file_server.py"


:: appium server服务
start cmd /k "cd C:\zyc_work\gitlab_code\AutoTestRPAServer && appium --address 0.0.0.0 --port 4723 --base-path /wd/hub"
start cmd /k "cd C:\zyc_work\gitlab_code\AutoTestRPAServer && appium --address 0.0.0.0 --port 4724 --base-path /wd/hub"
start cmd /k "cd C:\zyc_work\gitlab_code\AutoTestRPAServer && appium --address 0.0.0.0 --port 4725 --base-path /wd/hub"


:: 等待 2 秒，让 appium server 就绪后再启动引擎
timeout /t 2 /nobreak >nul


:: 引擎服务
start cmd /k "activate engine_env && cd C:\zyc_work\gitlab_code\AutoTestRPAServer && python rpa_service.py --no-agent --device-id 10AD952G9H000G2 --ws-port 8765 --appium-port 4723"
start cmd /k "activate engine_env && cd C:\zyc_work\gitlab_code\AutoTestRPAServer && python rpa_service.py --no-agent --device-id RFCX60B0LBN --ws-port 8766 --appium-port 4724"
start cmd /k "activate engine_env && cd C:\zyc_work\gitlab_code\AutoTestRPAServer && python rpa_service.py --no-agent --device-id QOIJNZSCEAUC75Z5 --ws-port 8767 --appium-port 4725"
