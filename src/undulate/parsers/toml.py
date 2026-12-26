import undulate.logger as log

from typing import Dict, Tuple


def parse(filepath: str) -> Tuple[bool, Dict]:
    """
    Parse a toml file
    """
    ans = {}
    try:
        import toml

        with open(filepath, "r", encoding="utf-8") as fp:
            ans = toml.load(fp)
    except FileNotFoundError:
        log.fatal(log.FILE_NOT_FOUND % filepath)
    except ImportError:
        log.fatal(log.TOML_IMPORT)
    except toml.TomlDecodeError as e:
        log.fatal(log.SYNTAX_ERROR % (e.msg, e.lineno))
    return (0, ans)
