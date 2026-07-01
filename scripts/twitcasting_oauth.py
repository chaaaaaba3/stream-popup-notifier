from __future__ import annotations

import argparse
import asyncio
import secrets
import sys
import time
import webbrowser
from dataclasses import dataclass
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.env import env_value
from app.core.logger import register_secret_value, setup_logging
from app.core.secrets import SecretStore
from app.core.storage import JsonStorage
from app.platforms.base import ProviderAuthError, ProviderError, ProviderNetworkError
from app.platforms.twitcasting import TwitCastingProvider


@dataclass
class CallbackResult:
    done: bool = False
    code: str = ""
    error: str = ""
    error_description: str = ""


class ReusableHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True


def _env_file(root: Path) -> Path:
    return root / ".env"


def _load_value(config: dict, key: str, root: Path) -> str | None:
    env_name = str(config.get(key, ""))
    if not env_name:
        return None
    return env_value(env_name, env_file=_env_file(root))


def _required_oauth_values(config: dict, root: Path) -> tuple[str, str, str]:
    client_id = _load_value(config, "client_id_env", root)
    client_secret = _load_value(config, "client_secret_env", root)
    redirect_uri = _load_value(config, "redirect_uri_env", root)
    missing = []
    if not client_id:
        missing.append(str(config.get("client_id_env", "TWITCASTING_CLIENT_ID")))
    if not client_secret:
        missing.append(str(config.get("client_secret_env", "TWITCASTING_CLIENT_SECRET")))
    if not redirect_uri:
        missing.append(str(config.get("redirect_uri_env", "TWITCASTING_REDIRECT_URI")))
    if missing:
        raise SystemExit(
            ".env または環境変数に不足があります: "
            + ", ".join(missing)
            + "\n.env.example を参考に設定してください。"
        )
    register_secret_value(client_id)
    register_secret_value(client_secret)
    return client_id, client_secret, redirect_uri


def _extract_code(raw: str) -> str:
    value = raw.strip()
    if not value:
        return value
    parsed = urlparse(value)
    if parsed.query:
        query = parse_qs(parsed.query)
        code_values = query.get("code")
        if code_values:
            return code_values[0]
    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="TwitCasting OAuth token helper. Secrets are read from .env."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    authorize = subparsers.add_parser("authorize", help="認可URLを表示します。")
    authorize.add_argument("--scope", default=None, help="必要な場合だけscopeを指定します。")

    exchange = subparsers.add_parser(
        "exchange",
        help="認可codeをAccess Tokenへ交換し、既定ではkeyringへ保存します。",
    )
    exchange.add_argument("--code", required=True, help="認可code、またはcode付きリダイレクトURL。")
    exchange.add_argument(
        "--no-save",
        action="store_true",
        help="Access Tokenをkeyringへ保存しません。",
    )
    exchange.add_argument(
        "--no-verify",
        action="store_true",
        help="Token取得後のverify_credentials確認を省略します。",
    )

    login = subparsers.add_parser(
        "login",
        help="localhostで認可codeを受け取り、Access Token取得と保存まで実行します。",
    )
    login.add_argument("--scope", default=None, help="必要な場合だけscopeを指定します。")
    login.add_argument("--timeout", type=int, default=180, help="ブラウザ認可を待つ秒数。")
    login.add_argument(
        "--no-open",
        action="store_true",
        help="ブラウザを自動で開かず、認可URLだけ表示します。",
    )
    login.add_argument(
        "--no-save",
        action="store_true",
        help="Access Tokenをkeyringへ保存しません。",
    )
    login.add_argument(
        "--no-verify",
        action="store_true",
        help="Token取得後のverify_credentials確認を省略します。",
    )

    subparsers.add_parser("verify", help="keyringに保存済みのTokenで接続確認します。")
    return parser


async def _exchange_code(
    *,
    code: str,
    no_save: bool,
    no_verify: bool,
    storage: JsonStorage,
    provider: TwitCastingProvider,
) -> int:
    config = storage.load_config().setdefault("twitcasting", {})
    client_id, client_secret, redirect_uri = _required_oauth_values(config, storage.paths.root)
    code = _extract_code(code)
    register_secret_value(code)

    token = await provider.exchange_authorization_code(
        code=code,
        client_id=client_id,
        client_secret=client_secret,
        redirect_uri=redirect_uri,
    )
    if not no_save:
        key_name = str(config.get("access_token_key", "twitcasting_access_token"))
        SecretStore(str(config.get("service_name", "stream-popup-notifier"))).set(
            key_name,
            token.access_token,
        )
        config["access_token_saved"] = True
        full_config = storage.load_config()
        full_config["twitcasting"] = config
        storage.save_config(full_config)
        provider.secrets = SecretStore(str(config.get("service_name", "stream-popup-notifier")))

    if not no_verify:
        await provider.test_connection()

    print("TwitCasting OAuth Access Tokenを取得しました。")
    if not no_save:
        print("Access Tokenをkeyringへ保存しました。")
    if not no_verify:
        print("TwitCasting APIに接続できました。")
    print("Token値は安全のため表示しません。")
    return 0


async def _exchange(args: argparse.Namespace, storage: JsonStorage, provider: TwitCastingProvider) -> int:
    return await _exchange_code(
        code=str(args.code),
        no_save=bool(args.no_save),
        no_verify=bool(args.no_verify),
        storage=storage,
        provider=provider,
    )


def _response_html(title: str, message: str, *, ok: bool) -> bytes:
    accent = "#ff7ab8" if ok else "#ff4f78"
    body = f"""<!doctype html>
<html lang="ja">
<head>
  <meta charset="utf-8">
  <title>{escape(title)}</title>
  <style>
    body {{
      background: #141019;
      color: #fff;
      font-family: "Yu Gothic UI", "Meiryo", sans-serif;
      display: grid;
      place-items: center;
      min-height: 100vh;
      margin: 0;
    }}
    main {{
      border: 1px solid #ffd1e8;
      border-radius: 22px;
      padding: 28px 32px;
      max-width: 560px;
      background: #2b2230;
      box-shadow: 0 0 28px rgba(255, 122, 184, .22);
    }}
    h1 {{ color: {accent}; font-size: 24px; }}
    p {{ line-height: 1.75; }}
  </style>
</head>
<body>
  <main>
    <h1>{escape(title)}</h1>
    <p>{escape(message)}</p>
  </main>
</body>
</html>"""
    return body.encode("utf-8")


def _wait_for_callback(redirect_uri: str, state: str, timeout: int) -> str:
    parsed = urlparse(redirect_uri)
    host = parsed.hostname or ""
    port = parsed.port or 80
    expected_path = parsed.path or "/"
    if parsed.scheme != "http" or host not in {"localhost", "127.0.0.1"}:
        raise ProviderAuthError(
            "TwitCasting OAuth redirect URI must be http://localhost[/path] or http://localhost:<port>/...",
            user_message=(
                "localhostで自動受信するには、Redirect URIを "
                "http://localhost/パス または http://localhost:ポート番号/パス の形式にしてください。"
            ),
            status_label="OAuth設定",
        )

    bind_host = host
    result = CallbackResult()

    class CallbackHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            return

        def do_GET(self) -> None:
            request = urlparse(self.path)
            if request.path != expected_path:
                self._send_page(
                    404,
                    "TwitCasting OAuth",
                    "このURLはOAuthの戻り先ではありません。",
                    ok=False,
                )
                return

            query = parse_qs(request.query)
            returned_state = (query.get("state") or [""])[0]
            if returned_state != state:
                result.done = True
                result.error = "state_mismatch"
                self._send_page(
                    400,
                    "認証を確認できませんでした",
                    "stateが一致しません。もう一度やり直してください。",
                    ok=False,
                )
                return

            error = (query.get("error") or [""])[0]
            if error:
                result.done = True
                result.error = error
                result.error_description = (query.get("error_description") or [""])[0]
                self._send_page(
                    400,
                    "認証がキャンセルされました",
                    result.error_description or error,
                    ok=False,
                )
                return

            code = (query.get("code") or [""])[0]
            if not code:
                result.done = True
                result.error = "missing_code"
                self._send_page(
                    400,
                    "認証コードを受け取れませんでした",
                    "戻りURLにcodeが含まれていませんでした。",
                    ok=False,
                )
                return

            result.done = True
            result.code = code
            self._send_page(
                200,
                "TwitCasting認証を受け取りました",
                "このタブは閉じて大丈夫です。アプリ側でAccess Tokenを取得しています。",
                ok=True,
            )

        def _send_page(self, status: int, title: str, message: str, *, ok: bool) -> None:
            body = _response_html(title, message, ok=ok)
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    try:
        server = ReusableHTTPServer((bind_host, port), CallbackHandler)
    except OSError as exc:
        raise ProviderNetworkError(
            f"TwitCasting OAuth local callback server failed: {exc}",
            user_message=(
                f"localhost:{port} を開けませんでした。"
                "既に別のアプリが使っている可能性があります。"
            ),
            status_label="OAuth待機",
        ) from exc

    deadline = time.monotonic() + max(10, timeout)
    try:
        while time.monotonic() < deadline and not result.done:
            server.timeout = min(1.0, max(0.1, deadline - time.monotonic()))
            server.handle_request()
    finally:
        server.server_close()

    if not result.done:
        raise ProviderNetworkError(
            "TwitCasting OAuth callback timed out",
            user_message="TwitCasting OAuthの戻りURLを受信できませんでした。もう一度やり直してください。",
            status_label="OAuth待機",
        )
    if result.error:
        raise ProviderAuthError(
            f"TwitCasting OAuth callback error: {result.error}",
            user_message="TwitCasting OAuthの認証が完了しませんでした。もう一度やり直してください。",
            status_label="OAuth確認",
        )
    register_secret_value(result.code)
    return result.code


async def _login(args: argparse.Namespace, storage: JsonStorage, provider: TwitCastingProvider) -> int:
    config = storage.load_config().setdefault("twitcasting", {})
    client_id, client_secret, redirect_uri = _required_oauth_values(config, storage.paths.root)
    register_secret_value(client_secret)
    state = secrets.token_urlsafe(24)
    url = provider.build_authorization_url(
        client_id=client_id,
        state=state,
        scope=args.scope,
    )

    print("localhostでTwitCasting OAuthの戻りURLを待機します。")
    print("認可URL:")
    print(url)
    if not args.no_open:
        webbrowser.open(url)
    code = _wait_for_callback(redirect_uri, state, int(args.timeout))
    return await _exchange_code(
        code=code,
        no_save=bool(args.no_save),
        no_verify=bool(args.no_verify),
        storage=storage,
        provider=provider,
    )


async def _verify(provider: TwitCastingProvider) -> int:
    await provider.test_connection()
    print("TwitCasting APIに接続できました。")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    storage = JsonStorage()
    storage.ensure_files()
    logger = setup_logging(storage.paths.log_file)
    config = storage.load_config().setdefault("twitcasting", {})
    secret_store = SecretStore(str(config.get("service_name", "stream-popup-notifier")))
    provider = TwitCastingProvider(config, secret_store, logger)

    try:
        if args.command == "authorize":
            client_id = _load_value(config, "client_id_env", storage.paths.root)
            redirect_uri = _load_value(config, "redirect_uri_env", storage.paths.root)
            missing = []
            if not client_id:
                missing.append(str(config.get("client_id_env", "TWITCASTING_CLIENT_ID")))
            if missing:
                raise SystemExit(
                    ".env または環境変数に不足があります: "
                    + ", ".join(missing)
                    + "\n.env.example を参考に設定してください。"
                )
            register_secret_value(client_id)
            state = secrets.token_urlsafe(24)
            url = provider.build_authorization_url(
                client_id=client_id,
                state=state,
                scope=args.scope,
            )
            print("次のURLをブラウザで開いて許可してください。")
            print(url)
            print("")
            if not redirect_uri:
                print("注意: exchange にはTWITCASTING_REDIRECT_URIが必要です。")
                print("")
            print("戻ってきたURLのstateが以下と一致することを確認してください。")
            print(state)
            print("その後、codeを exchange コマンドへ渡してください。")
            return 0
        if args.command == "exchange":
            return asyncio.run(_exchange(args, storage, provider))
        if args.command == "login":
            return asyncio.run(_login(args, storage, provider))
        if args.command == "verify":
            return asyncio.run(_verify(provider))
    except ProviderError as exc:
        logger.warning("TwitCasting OAuth helper failed: %s", exc)
        print(exc.user_message, file=sys.stderr)
        return 1
    except Exception:
        logger.exception("TwitCasting OAuth helper unexpected failure")
        print("TwitCasting OAuth処理で予期しないエラーが発生しました。logs/app.logを確認してください。", file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
