from engines.tesseract import TesseractEngine
from PIL import Image

engine = TesseractEngine()
languages = ['eng', 'tam', 'ben', 'deu', 'tel']  # The configured languages

for i in range(1, 5):
    path = f'data/processed/rendered/5844fcf7eddefa1e/page_{i:04d}.png'
    print(f'--- Testing page_{i:04d}.png ---')
    result = engine.process_image(path, languages=languages)
    print(f'Transcription: {result.transcription[:200]}...')
    print(f'Confidence: {result.confidence_score}')
    print(f'Error: {result.error}')
    print()