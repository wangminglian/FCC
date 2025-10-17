# Quick dev server runner
import os
from server.app import create_app

if __name__ == '__main__':
    app = create_app()
    cfg = app.config['PYSV_CFG']
    app.run(host=cfg.get('host','0.0.0.0'), port=int(cfg.get('port',8080)), debug=bool(cfg.get('debug', False)))
