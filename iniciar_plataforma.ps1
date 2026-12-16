Write-Host "Iniciando Plataforma de Estudos Petrobras (Engenheiro de Equipamentos Jr. - Mecanica)..." -ForegroundColor Green
& "$PSScriptRoot\.venv\Scripts\python.exe" -m streamlit run "$PSScriptRoot\app\Home.py"
