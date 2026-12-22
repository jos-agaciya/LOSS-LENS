import uvicorn
from app.config import settings
from scripts.seed_demo import seed

if __name__ == "__main__":
    _ = settings.secret_key
    if settings.demo_mode:
        seed()
    import argparse,threading,time
    from pathlib import Path
    parser=argparse.ArgumentParser()
    parser.add_argument("--stop-file",type=Path)
    args=parser.parse_args()
    server=uvicorn.Server(uvicorn.Config("app.main:app",host=settings.host,port=settings.port))
    if args.stop_file:
        def watch():
            while not args.stop_file.exists():
                time.sleep(.1)
            server.should_exit=True
        threading.Thread(target=watch,daemon=True).start()
    server.run()
