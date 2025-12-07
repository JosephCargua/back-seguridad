"""
Configuración de Gunicorn para producción con SSL
"""
import multiprocessing
import os

bind = os.environ.get('GUNICORN_BIND', '0.0.0.0:8000')
workers = multiprocessing.cpu_count() * 2 + 1
worker_class = 'sync'
worker_connections = 1000
timeout = 30
keepalive = 2
max_requests = 1000
max_requests_jitter = 50

ssl_certfile = os.environ.get('SSL_CERT_FILE', None)
ssl_keyfile = os.environ.get('SSL_KEY_FILE', None)

if ssl_certfile and ssl_keyfile:
    bind = f"0.0.0.0:{os.environ.get('SSL_PORT', '8443')}"

accesslog = '-'
errorlog = '-'
loglevel = os.environ.get('LOG_LEVEL', 'info')

def when_ready(server):
    server.log.info("Servidor Gunicorn iniciado con SSL")

def worker_int(worker):
    worker.log.info("Worker recibió señal INT o QUIT")

def on_reload(server):
    server.log.info("Servidor recargado")

