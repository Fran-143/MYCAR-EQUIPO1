$env:JAVA_HOME = "C:\Program Files\Eclipse Adoptium\jdk-21.0.12.101-hotspot"
$env:Path = $env:JAVA_HOME + "\bin;" + $env:Path
Set-Location "C:\Proyectos\MyCarEquipo1-deploy-fcm-v63"
& ".\scripts\rf23_recordatorios_aislados.ps1"
exit $LASTEXITCODE
