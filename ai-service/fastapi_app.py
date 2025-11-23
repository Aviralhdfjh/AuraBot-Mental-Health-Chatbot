import random
import re
from flask import Flask, request, jsonify
from nltk.sentiment.vader import SentimentIntensityAnalyzer
import nltk
from datetime import datetime
import google.generativeai as genai

app = Flask(__name__)

# Initialize sentiment analyzer
try:
    nltk.data.find('sentiment/vader_lexicon.zip')
except:
    nltk.download('vader_lexicon')
sia = SentimentIntensityAnalyzer()

# Initialize Gemini
genai_model = genai.GenerativeModel('gemini-2.5-flash-preview-09-2025')

# Crisis keywords
CRISIS_KEYWORDS = ['suicide', 'kill myself', 'end my life', 'want to die', 
                   'self harm', 'hurt myself', 'not worth living']

# Enhanced response templates with more detail
RESPONSES = {
    'positive': [
        "That's wonderful to hear! It sounds like you're in a really good place right now. What's been the highlight of your day? I'd love to hear more about what's bringing you joy.",
        "I'm so glad things are going well for you! Positive moments like these are worth celebrating. What do you think has contributed most to feeling this way?",
        "Your positive energy is wonderful! It's great to see you thriving. How are you planning to keep this momentum going? Sometimes sharing what's working helps us appreciate it even more."
    ],
    'negative': [
        "I'm sorry you're going through this difficult time. Your feelings are completely valid, and it takes courage to share them. Remember that it's okay to not be okay sometimes. What feels most overwhelming right now? Sometimes talking through specific concerns can help lighten the load.",
        "That sounds really tough, and I want you to know I'm here for you. Challenging emotions are part of being human. Have you been able to talk to anyone else about this? Sometimes reaching out to trusted friends, family, or a counselor can make a real difference.",
        "It's okay to not be okay, and acknowledging difficult feelings is actually an important step. You're being brave by opening up about this. What kind of support do you think would help you most right now? Remember, small steps forward still count as progress."
    ],
    'neutral': [
        "Thanks for sharing that with me. I'm here and listening. Is there something specific on your mind that you'd like to explore? Sometimes talking things through can help clarify our thoughts and feelings.",
        "I'm here to listen whenever you're ready to talk more. How have things been going for you lately? Even if nothing feels particularly urgent, it's always valuable to check in with ourselves about how we're really doing.",
        "I appreciate you opening up. How are you feeling about everything right now? Sometimes it helps to just express what's on our mind, even if we're not sure exactly how we feel about it yet."
    ],
    'crisis': (
        "It sounds like you're in serious distress, and I'm very concerned about your wellbeing. Please know that you don't have to face this alone - there are people who care and want to help you right now.\n\n"
        "**Immediate support available:**\n"
        "• National Suicide Prevention Helpline (India): 111\n"
        "• State Mansik Swasthya Helpline (UP): 104\n"
        "• Vandrevala Foundation (24/7): 1860-2662-345\n\n"
        "These feelings can feel overwhelming, but they are temporary. Please reach out to one of these helplines - trained counselors are available right now to support you through this crisis."
    )
}

def detect_crisis(text):
    """Check if message contains crisis keywords"""
    text_lower = text.lower()
    return any(keyword in text_lower for keyword in CRISIS_KEYWORDS)

def get_sentiment_category(score):
    """Convert sentiment score to category"""
    if score > 0.05:
        return 'positive'
    elif score < -0.05:
        return 'negative'
    return 'neutral'

@app.route('/api/v1/chat/process', methods=['POST'])
def process_chat():
    """Main chat endpoint with NLP and crisis detection"""
    try:
        data = request.get_json()
        
        if not data or 'message' not in data or 'user_id' not in data:
            return jsonify({'error': 'Message and user_id required'}), 400
        
        user_id = data['user_id']
        message = data['message'].strip()
        
        if not message:
            return jsonify({'error': 'Message cannot be empty'}), 400
        
        # Crisis detection
        is_crisis = detect_crisis(message)
        
        if is_crisis:
            return jsonify({
                'response_text': RESPONSES['crisis'],
                'crisis_flag': True,
                'sentiment': 'Crisis',
                'timestamp': datetime.utcnow().isoformat()
            })
        
        # Sentiment analysis
        sentiment_score = sia.polarity_scores(message)['compound']
        sentiment_category = get_sentiment_category(sentiment_score)
        
        # Generate response with Gemini
        try:
            prompt = (
                f"You are AuraBot, a caring mental health support companion.\n"
                f"User message: \"{message}\"\n"
                f"Sentiment: {sentiment_category}\n\n"
                "Respond with empathy and support. Ask open-ended questions. "
                "Do NOT give medical advice. Keep it conversational and warm."
            )
            
            gen_response = genai_model.generate_content(prompt)
            response_text = gen_response.text.strip()
            
        except Exception:
            # Fallback to template responses
            response_text = random.choice(RESPONSES[sentiment_category])
        
        return jsonify({
            'response_text': response_text,
            'crisis_flag': False,
            'sentiment': sentiment_category.capitalize(),
            'sentiment_score': sentiment_score,
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        return jsonify({'error': f'Server error: {str(e)}'}), 500

@app.route('/api/v1/user/log_mood', methods=['POST'])
def log_mood():
    """Log user mood"""
    try:
        data = request.get_json()
        
        if not data or 'user_id' not in data or 'mood_level' not in data:
            return jsonify({'error': 'user_id and mood_level required'}), 400
        
        mood_level = int(data['mood_level'])
        
        if not (1 <= mood_level <= 10):
            return jsonify({'error': 'mood_level must be 1-10'}), 400
        
        mood_entry = {
            'mood_level': mood_level,
            'timestamp': datetime.utcnow().isoformat(),
            'notes': data.get('notes', '')
        }
        
        return jsonify({
            'success': True,
            'message': 'Mood logged successfully',
            'mood_entry': mood_entry
        })
        
    except Exception as e:
        return jsonify({'error': f'Server error: {str(e)}'}), 500

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'service': 'AuraBot API'})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)