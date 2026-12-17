#!/usr/bin/env python
"""Test Vision AI with real API call."""

from dotenv import load_dotenv
load_dotenv()

from engines.vision_ai import VisionAIEngine
from PIL import Image
import tempfile
import os

print("=" * 60)
print("Vision AI Real API Test")
print("=" * 60)
print()

engine = VisionAIEngine()
print(f"Engine ID: {engine.engine_id}")
print(f"Version: {engine.version}")
print(f"Client initialized: {engine.client is not None}")
print(f"API key configured: {engine.api_key is not None}")
print()

# Create a simple test image
print("Creating test image...")
test_img = Image.new('RGB', (800, 1000), color='white')

with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
    test_img.save(tmp.name, format='PNG')
    img_path = tmp.name

print(f"Test image: {img_path}")
print()

# Make real Vision AI call
print("Calling Vision AI API...")
try:
    result = engine.process_image(img_path)
    print(f"Transcription: '{result.transcription[:100]}'...")
    print(f"Confidence: {result.confidence_score}")
    print(f"Processing time: {result.processing_time_ms}ms")
    print(f"Model version: {result.model_version}")
    print(f"Language: {result.language}")
    print(f"Error: {result.error}")
    print()
    
    if result.error:
        print("RESULT: Vision AI call attempted but returned error")
        print(f"  Error details: {result.error[:150]}")
        print("  This is expected with placeholder API key.")
        print("  System correctly reports error instead of silently falling back.")
    elif result.transcription:
        print("RESULT: Vision AI transcription succeeded!")
    else:
        print("RESULT: Vision AI returned empty transcription")
    
except Exception as e:
    print(f"RESULT: Vision AI call failed with exception")
    print(f"  {type(e).__name__}: {str(e)[:200]}")

# Clean up
try:
    os.unlink(img_path)
except:
    pass

print()
print("=" * 60)
print("Vision AI Test Complete")
print("=" * 60)