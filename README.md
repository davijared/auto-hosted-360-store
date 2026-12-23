# Auto-Hosted 360 Store

Gerenciador self-hosted em Docker/CasaOS para organizar jogos de Xbox 360 (RGH/Aurora) e enviar via FTP para o console.

## Configuracao validada
- Porta da API/UI: 8088
- Xbox 360 FTP: 192.168.100.13:21
- Credenciais FTP: xboxftp / xboxftp
- Destino remoto (remote_root): /Hdd1/Game

## Subir no homelab
sudo docker compose up -d --build

## Uso rapido
1. Acesse http://<IP-DO-HOMELAB>:8088
2. Confira a biblioteca e o FTP
3. Envie o jogo e acompanhe em /api/ftp/progress
