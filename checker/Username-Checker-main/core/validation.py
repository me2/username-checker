import re
from config.settings import settings

class Validator:
    _format_pattern = re.compile(r'^[a-zA-Z0-9._-]+$')
    _instagram_pattern = re.compile(r'^[a-zA-Z0-9._]+$')
    _consecutive_dots = re.compile(r'\.\.')

    _github_defaults = {
        "min_length": 1,
        "max_length": 39,
        "allow_hyphen": True,
        "allow_underscore": False,
        "allow_dot": False,
        "forbid_leading_hyphen": True,
        "forbid_trailing_hyphen": True,
        "forbid_double_hyphen": True
    }

    _pinterest_defaults = {
        "min_length": 3,
        "max_length": 30,
        "allow_hyphen": True,
        "allow_underscore": True,
        "allow_dot": True,
        "forbid_numeric_only": True
    }

    _instagram_defaults = {
        "min_length": 1,
        "max_length": 30,
        "allow_underscore": True,
        "allow_dot": True,
        "forbid_numeric_only": True,
        "forbid_leading_dot": True,
        "forbid_trailing_dot": True,
        "forbid_consecutive_dots": True
    }
    
    @staticmethod
    def validate_format(username):
        if not username: return False
        if not Validator._format_pattern.match(username): return False
        return True

    @staticmethod
    def _to_int(value, default):
        try:
            return int(value)
        except Exception:
            return default

    @staticmethod
    def _to_bool(value, default):
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            lowered = value.strip().lower()
            if lowered in {"1", "true", "yes", "on"}:
                return True
            if lowered in {"0", "false", "no", "off"}:
                return False
        return default

    @staticmethod
    def _get_rules(platform_name, defaults):
        loaded = settings.get(f"username_rules.{platform_name}", {}) or {}
        if not isinstance(loaded, dict):
            return dict(defaults)
        merged = dict(defaults)
        merged.update(loaded)
        return merged

    @staticmethod
    def _build_pattern(allow_hyphen=True, allow_underscore=False, allow_dot=False):
        extras = []
        if allow_hyphen:
            extras.append("-")
        if allow_underscore:
            extras.append("_")
        if allow_dot:
            extras.append(".")
        escaped = "".join(re.escape(ch) for ch in extras)
        return re.compile(rf'^[a-zA-Z0-9{escaped}]+$')

    @staticmethod
    def check_pinterest(username):
        rules = Validator._get_rules("pinterest", Validator._pinterest_defaults)

        min_length = max(1, Validator._to_int(rules.get("min_length"), 3))
        max_length = max(min_length, Validator._to_int(rules.get("max_length"), 30))
        if len(username) < min_length or len(username) > max_length:
            return False

        pattern = Validator._build_pattern(
            allow_hyphen=Validator._to_bool(rules.get("allow_hyphen"), True),
            allow_underscore=Validator._to_bool(rules.get("allow_underscore"), True),
            allow_dot=Validator._to_bool(rules.get("allow_dot"), True)
        )
        if not pattern.match(username):
            return False

        if Validator._to_bool(rules.get("forbid_numeric_only"), True) and username.isdigit():
            return False

        return True

    @staticmethod
    def check_github(username):
        rules = Validator._get_rules("github", Validator._github_defaults)

        min_length = max(1, Validator._to_int(rules.get("min_length"), 1))
        max_length = max(min_length, Validator._to_int(rules.get("max_length"), 39))
        if len(username) < min_length or len(username) > max_length:
            return False

        pattern = Validator._build_pattern(
            allow_hyphen=Validator._to_bool(rules.get("allow_hyphen"), True),
            allow_underscore=Validator._to_bool(rules.get("allow_underscore"), False),
            allow_dot=Validator._to_bool(rules.get("allow_dot"), False)
        )
        if not pattern.match(username):
            return False

        if Validator._to_bool(rules.get("forbid_leading_hyphen"), True) and username.startswith('-'):
            return False
        if Validator._to_bool(rules.get("forbid_trailing_hyphen"), True) and username.endswith('-'):
            return False
        if Validator._to_bool(rules.get("forbid_double_hyphen"), True) and '--' in username:
            return False

        return True

    @staticmethod
    def check_instagram(username):
        rules = Validator._get_rules("instagram", Validator._instagram_defaults)

        min_length = max(1, Validator._to_int(rules.get("min_length"), 1))
        max_length = max(min_length, Validator._to_int(rules.get("max_length"), 30))
        if len(username) < min_length or len(username) > max_length:
            return False

        pattern = Validator._build_pattern(
            allow_hyphen=False,
            allow_underscore=Validator._to_bool(rules.get("allow_underscore"), True),
            allow_dot=Validator._to_bool(rules.get("allow_dot"), True)
        )
        if not pattern.match(username):
            return False

        if Validator._to_bool(rules.get("forbid_leading_dot"), True) and username.startswith('.'):
            return False
        if Validator._to_bool(rules.get("forbid_trailing_dot"), True) and username.endswith('.'):
            return False
        if Validator._to_bool(rules.get("forbid_consecutive_dots"), True) and Validator._consecutive_dots.search(username):
            return False
        if Validator._to_bool(rules.get("forbid_numeric_only"), True) and username.isdigit():
            return False

        return True
