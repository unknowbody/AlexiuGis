# AlexiuGIS Ubuntu 24 service

## Stop the old nohup process

If the service was started with:

```bash
nohup python3 app.py &
```

stop it with one of these methods:

```bash
ps -ef | grep '[p]ython3 app.py'
kill <PID>
```

If it does not exit:

```bash
kill -9 <PID>
```

If you know the app port is `8000`, you can also find the process by port:

```bash
sudo lsof -i :8000
sudo kill <PID>
```

## Install as a systemd service

Assume the project is deployed to `/home/alexiu/AlexiuAPP`.

```bash
sudo mkdir -p /home/alexiu/AlexiuAPP
sudo cp -a ./ /home/alexiu/AlexiuAPP/
sudo chown -R www-data:www-data v

sudo cp /home/alexiu/AlexiuAPP/deploy/alexiugis.service /etc/systemd/system/alexiugis.service
sudo systemctl daemon-reload
sudo systemctl enable alexiugis
sudo systemctl start alexiugis
```

## Manage the service

```bash
sudo systemctl start alexiugis
sudo systemctl stop alexiugis
sudo systemctl restart alexiugis
sudo systemctl status alexiugis --no-pager
sudo journalctl -u alexiugis -f
```

Or use the helper script:

```bash
chmod +x /home/alexiu/AlexiuAPP/deploy/alexiugisctl.sh
/home/alexiu/AlexiuAPP/deploy/alexiugisctl.sh start
/home/alexiu/AlexiuAPP/deploy/alexiugisctl.sh restart
/home/alexiu/AlexiuAPP/deploy/alexiugisctl.sh stop
/home/alexiu/AlexiuAPP/deploy/alexiugisctl.sh logs
```

## Change host or port

Edit:

```bash
sudo nano /etc/systemd/system/alexiugis.service
```

Then change:

```ini
Environment=ALEXIUGIS_HOST=0.0.0.0
Environment=ALEXIUGIS_PORT=8000
```

Apply changes:

```bash
sudo systemctl daemon-reload
sudo systemctl restart alexiugis
```
