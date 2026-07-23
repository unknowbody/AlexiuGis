#!/usr/bin/env bash
set -euo pipefail

SERVICE_NAME="alexiugis"

case "${1:-}" in
  start)
    sudo systemctl start "${SERVICE_NAME}"
    ;;
  stop)
    sudo systemctl stop "${SERVICE_NAME}"
    ;;
  restart)
    sudo systemctl restart "${SERVICE_NAME}"
    ;;
  status)
    sudo systemctl status "${SERVICE_NAME}" --no-pager
    ;;
  enable)
    sudo systemctl enable "${SERVICE_NAME}"
    ;;
  disable)
    sudo systemctl disable "${SERVICE_NAME}"
    ;;
  logs)
    sudo journalctl -u "${SERVICE_NAME}" -f
    ;;
  *)
    echo "Usage: $0 {start|stop|restart|status|enable|disable|logs}"
    exit 1
    ;;
esac
