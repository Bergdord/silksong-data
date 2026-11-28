@echo off
rem 丝之歌图鉴查看器：启动本地 HTTP 服务并打开浏览器
cd /d "E:\blender\丝之歌"
start "" "http://localhost:8765/web/index.html"
"D:\Program Files\Blender Foundation\Blender 5.2\5.2\python\bin\python.exe" -m http.server 8765 --bind 127.0.0.1 --directory "E:\blender\丝之歌"
