# demoapp

Tiny demo application.

Configuration currently lives in `config/settings.ini` and is loaded by
`app.config.load_settings()`. The example below uses the legacy INI format:

    [server]
    host = 127.0.0.1
    port = 8080

See `docs/configuration.md` for details.

Run the tests:

    python3 -m unittest discover -s tests -v
