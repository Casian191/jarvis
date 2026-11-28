"""Die Conrad-Stimme aus der ursprünglichen JARVIS-Vorlage."""
import asyncio
import re
import edge_tts


def clean(text):
    text = re.sub(r'```.*?```', 'Den Code findest du im Arbeitsordner.', text, flags=re.S)
    return re.sub(r'[*_`#>|]', '', re.sub(r'https?://\S+', '', text)).strip()[:2000]


class SpeechError(ValueError):
    pass


async def synthesize(text):
    text = clean(text)
    if not text:
        raise ValueError('Kein sprechbarer Text vorhanden.')
    # A new connection is required for each retry; never reuse a consumed stream.
    async with asyncio.timeout(45):
        for attempt in range(3):
            try:
                speech = edge_tts.Communicate(text, 'de-DE-ConradNeural', rate='-8%', pitch='-8Hz')
                chunks = []
                async for chunk in speech.stream():
                    if chunk['type'] == 'audio':
                        chunks.append(chunk['data'])
                if not chunks:
                    raise ValueError('Edge-TTS hat kein Audio geliefert.')
                return b''.join(chunks)
            except Exception as error:
                retryable = (getattr(error, 'status', None) in (403, 429, 500, 502, 503, 504)
                             or isinstance(error, (OSError, TimeoutError))
                             or type(error).__name__ in ('NoAudioReceived', 'ServerDisconnectedError', 'ClientConnectorError'))
                if not retryable or attempt == 2:
                    raise
                await asyncio.sleep(attempt + 1)
