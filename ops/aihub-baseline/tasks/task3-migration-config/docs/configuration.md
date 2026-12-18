# Configuration

Settings are read from `config/settings.ini` with Python's `configparser`.
The file uses INI syntax:

    [server]
    host = 127.0.0.1
    port = 8080
    debug = false

    [database]
    url = postgresql://localhost/app
    pool_size = 5

`load_settings()` returns the parsed values with integers and booleans typed.
Do not commit real credentials.
