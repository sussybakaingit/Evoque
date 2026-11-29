from pathlib import Path
from urllib.parse import urlparse


SUPPORTED_DOMAINS = ("tiktok.com", "instagram.com", "youtube.com", "youtu.be")


def is_supported_url(url: str) -> bool:
    host = urlparse(url).hostname
    if not host:
        return False

    host = host.lower().removeprefix("www.")
    return any(host == domain or host.endswith(f".{domain}") for domain in SUPPORTED_DOMAINS)


def download_video(url: str, output_dir: str | Path) -> str:
    """Download a supported social video/audio URL and return the local file path."""
    if not is_supported_url(url):
        raise ValueError("Unsupported platform. Supported: TikTok, Instagram, YouTube")

    try:
        import yt_dlp
    except ImportError as exc:
        raise RuntimeError("yt-dlp is not installed. Run pip install -r requirements.txt.") from exc

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": str(output_path / "%(id)s.%(ext)s"),
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            requested = info.get("requested_downloads") or []
            if requested and requested[0].get("filepath"):
                return str(requested[0]["filepath"])
            return ydl.prepare_filename(info)
    except Exception as exc:
        raise RuntimeError(f"Video download failed: {exc}") from exc
