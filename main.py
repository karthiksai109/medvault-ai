"""MedVault AI — Entry Point

Starts the clinical agent loop and the live dashboard simultaneously.
"""
import threading
import structlog
import uvicorn

structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.dev.ConsoleRenderer(),
    ],
    wrapper_class=structlog.make_filtering_bound_logger(0),
)

logger = structlog.get_logger()


def main():
    from agent.medvault import MedVaultAgent
    from agent.dashboard import app, init_dashboard

    agent = MedVaultAgent()
    init_dashboard(agent.db, agent.crypto)

    # Start dashboard in background thread
    def run_dashboard():
        logger.info("dashboard_started", port=agent.config.health_port, url=f"http://localhost:{agent.config.health_port}")
        uvicorn.run(app, host="0.0.0.0", port=agent.config.health_port, log_level="warning")

    dash_thread = threading.Thread(target=run_dashboard, daemon=True)
    dash_thread.start()

    # Run agent loop in main thread
    agent.run(interval=180)


if __name__ == "__main__":
    main()
