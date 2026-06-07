import io
import json
import aiohttp
from config.settings import Config


class TTSService:
    def __init__(self):
        self.api_key = Config.DASHSCOPE_API_KEY
        self.tts_url = "https://dashscope.aliyuncs.com/api/v1/services/audio/tts/speech-synthesis"
        self.tts_model = "sambert-zhichu-v1"
        self.audio_dir = Config.BASE_DIR / "data" / "audio"
        self.audio_dir.mkdir(parents=True, exist_ok=True)

    async def synthesize(self, text: str) -> bytes:
        headers = {
            "Authorization": "Bearer {}".format(self.api_key),
            "Content-Type": "application/json"
        }
        payload = {
            "model": self.tts_model,
            "input": {
                "text": text
            },
            "parameters": {
                "voice": "longxiaochun",
                "format": "mp3",
                "sample_rate": 48000,
                "volume": 50,
                "speech_rate": 0,
                "pitch_rate": 0
            }
        }
        async with aiohttp.ClientSession() as session:
            async with session.post(
                self.tts_url,
                headers=headers,
                json=payload
            ) as response:
                if response.status == 200:
                    audio_data = await response.read()
                    return audio_data
                else:
                    error_text = await response.text()
                    raise Exception("TTS请求失败: {} - {}".format(response.status, error_text))


tts_service = TTSService()
