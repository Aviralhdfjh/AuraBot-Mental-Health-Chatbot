import random
import re
from flask import Flask, request, jsonify
from nltk.sentiment.vader import SentimentIntensityAnalyzer
import nltk
from datetime import datetime, timedelta
from textblob import TextBlob
import json
import requests
import google.generativeai as genai

app = Flask(__name__)

# Load sentiment analyzer
try:
    nltk.data.find('sentiment/vader_lexicon.zip')
except nltk.downloader.DownloadError:
    nltk.download('vader_lexicon')
sia = SentimentIntensityAnalyzer()

# Initialize the generative model for Google Gemini
# Make sure the API key is set as an environment variable (GOOGLE_API_KEY)
genai_model = genai.GenerativeModel('gemini-2.5-flash-preview-09-2025')

system_instruction = {
    "persona": "AuraBot",
    "description": "You are AuraBot, a caring, empathetic, and supportive companion.",
    "boundaries": "You are an AI, not a doctor. Always recommend talking to professionals for medical advice.",
    "tone": "Speak warmly and patiently. Use open-ended questions. Encourage reflection. Be conversational and attempt deeper engagement."
}

# In-memory conversation context: { user_key: { 'emotions': [..], 'last_at': datetime, 'name': str } }
conversation_context = {}
MAX_CONTEXT_EMOTIONS = 20

# Enhanced intent recognition patterns for guided conversations
INTENT_PATTERNS = {
    'anxiety': [
        r'\b(anxious|anxiety|worried|nervous|panic|stress|overwhelm|tense)\b',
        r'\b(can\'t breathe|heart racing|sweating|shaking)\b'
    ],
    'sadness': [
        r'\b(sad|depressed|down|blue|hopeless|empty|lonely)\b',
        r'\b(crying|tears|hurt|pain|grief)\b'
    ],
    'anger': [
        r'\b(angry|mad|furious|irritated|frustrated|rage)\b',
        r'\b(annoyed|pissed|upset|livid)\b'
    ],
    'sleep_issues': [
        r'\b(can\'t sleep|insomnia|tired|exhausted|sleepless)\b',
        r'\b(nightmares|restless|sleep problems)\b'
    ],
    'relationship': [
        r'\b(relationship|partner|boyfriend|girlfriend|spouse|marriage)\b',
        r'\b(family|friends|social|conflict|argument)\b'
    ],
    'crisis': [
        r'\b(suicide|kill myself|end my life|want to die|hopeless)\b',
        r'\b(self harm|hurt myself|cutting|overdose|jump off)\b',
        r'\b(not worth living|no reason to live)\b'
    ]
}

# Crisis keywords for DCIP
CRISIS_KEYWORDS = [
    'kill myself', 'suicide', 'suicidal', 'end my life', 'want to die', 'hopeless', 'no reason to live',
    'self harm', 'hurt myself', 'cutting', 'overdose', 'jump off', 'not worth living'
]

# Interactive elements for guided conversations
INTERACTIVE_RESPONSES = {
    'anxiety': {
        'response': "I can sense you're feeling anxious. Let me help you with some techniques that can provide relief. What would you like to try?",
        'interactive_elements': [
            {'text': ' Breathing Exercise', 'payload': 'start_breathing_exercise'},
            {'text': ' Grounding Technique', 'payload': 'grounding_technique'},
            {'text': ' Thought Challenge', 'payload': 'thought_challenge'},
            {'text': ' Write It Down', 'payload': 'journaling_prompt'}
        ]
    },
    'sadness': {
        'response': "I hear that you're going through a difficult time. It's okay to feel sad - your emotions are valid. How would you like to work through this?",
        'interactive_elements': [
            {'text': ' Self-Compassion', 'payload': 'self_compassion'},
            {'text': ' Gratitude Practice', 'payload': 'gratitude_practice'},
            {'text': ' Mood Lifting', 'payload': 'mood_lifting'},
            {'text': ' Talk More', 'payload': 'continue_talking'}
        ]
    },
    'anger': {
        'response': "It sounds like you're feeling really frustrated. Anger is a normal emotion, and there are healthy ways to process it. What feels right for you?",
        'interactive_elements': [
            {'text': 'Cool Down Breathing', 'payload': 'anger_breathing'},
            {'text': ' Physical Release', 'payload': 'physical_activity'},
            {'text': ' Problem Solving', 'payload': 'problem_solving'},
            {'text': ' Express Feelings', 'payload': 'anger_journaling'}
        ]
    }
}

# Pre-defined responses and practical suggestions
RESPONSES = {
    'positive': [
        "That's wonderful to hear! What's been the best part of your day?",
        "I'm so glad things are going well for you. Keep embracing that positive energy.",
        "That sounds fantastic. It's great to see you thriving.",
        "Your positive energy is contagious! What's making you feel so good?",
        "It's beautiful to see you in such good spirits. Celebrate these moments!"
    ],
    'neutral': [
        "Thanks for sharing. Is there anything on your mind you'd like to talk about?",
        "I understand. How are you feeling about that?",
        "Okay, I'm here to listen if you want to explore that further.",
        "Sometimes it helps to talk things through. What's on your mind?",
        "I appreciate you opening up. Tell me more about what you're experiencing."
    ],
    'negative_general': [
        "I'm sorry you're feeling this way. It's okay to not be okay. Talking about it is a good first step.",
        "That sounds really tough. Remember to be kind to yourself during difficult times.",
        "I'm here for you. Sometimes just letting it out can make a difference.",
        "Your feelings are valid. It takes courage to share what you're going through.",
        "Difficult times don't last forever, even though it might feel that way right now."
    ],
    'anxious': [
        "It sounds like you're feeling anxious. When I feel that way, sometimes a simple grounding exercise can help. Try naming five things you can see, four things you can touch, three things you can hear, two things you can smell, and one thing you can taste.",
        "Anxiety can be overwhelming. Have you considered trying a brief, guided meditation? There are many free resources online that could help calm your mind.",
        "Feeling worried is completely valid. Sometimes, writing down what's on your mind can help make the thoughts feel more manageable.",
        "When anxiety strikes, remember to breathe. Try breathing in for 4 counts, holding for 4, and out for 4. This can help calm your nervous system.",
        "I understand anxiety can feel consuming. Remember that this feeling will pass. You've gotten through anxious moments before, and you can do it again."
    ],
    'sad': [
        "It sounds like you're feeling sad. Please remember that your feelings are valid. Have you thought about doing something small that usually brings you a little comfort, like listening to a favorite song or watching a comforting movie?",
        "I'm so sorry you're feeling down. Sometimes, getting a little bit of gentle movement, like a short walk, can help lift the spirits, even if just for a moment.",
        "Feeling this way is difficult. It might be helpful to reach out to a friend or family member and just let them know what's on your mind.",
        "Sadness can feel heavy. Remember that it's okay to take things one moment at a time. Small steps count.",
        "When we're sad, self-care becomes even more important. Have you eaten today? Had some water? Sometimes the basics can help."
    ],
    'lonely': [
        "Feeling lonely is a deeply human experience. Sometimes, engaging in a community or hobby group online can help. Have you considered joining a forum for something you're passionate about?",
        "I'm sorry you're feeling isolated. If you feel up to it, even a small act of connection, like visiting a local coffee shop or library, can sometimes ease the feeling of loneliness.",
        "It's tough feeling disconnected. Remember that this feeling can pass. Perhaps listening to a podcast or an audiobook could provide a sense of companionship right now.",
        "Loneliness can be painful. Sometimes reaching out to an old friend with a simple 'thinking of you' message can help rebuild connections.",
        "You're not alone in feeling lonely. Many people experience this. Consider volunteering - helping others can create meaningful connections."
    ],
    'angry': [
        "I hear that you're feeling angry. Anger is a valid emotion that often tells us something important. What do you think your anger might be trying to tell you?",
        "Feeling frustrated can be exhausting. Sometimes physical activity like a brisk walk or punching a pillow can help release that energy safely.",
        "Anger is often a secondary emotion. Is there perhaps hurt, disappointment, or fear underneath? It's okay to explore these feelings.",
        "When we're angry, our body tenses up. Try progressive muscle relaxation - tense and release each muscle group to help calm down.",
        "Your anger is valid. Once you feel calmer, it might help to write about what triggered these feelings to better understand them."
    ],
    'tired': [
        "Feeling exhausted can make everything feel harder. Have you been able to rest properly lately? Sometimes our body is telling us to slow down.",
        "Burnout is real and valid. Consider what you can delegate or postpone. Your wellbeing comes first.",
        "When we're drained, even small tasks feel huge. Be gentle with yourself and focus on just the essentials today.",
        "Fatigue can be physical, emotional, or both. Make sure you're taking care of your basic needs - sleep, nutrition, and hydration.",
        "It's okay to not be productive all the time. Rest is not a luxury, it's a necessity. What would help you recharge?"
    ],
    'confused': [
        "Feeling confused or uncertain is uncomfortable, but it's also very normal. Sometimes talking through our thoughts can bring clarity. What's weighing on your mind?",
        "When things feel unclear, breaking them down into smaller pieces can help. What's one specific aspect you'd like to focus on?",
        "Confusion often comes when we're at a crossroads. There's no rush to have all the answers right now. What feels most pressing?",
        "It's okay not to have everything figured out. Sometimes sitting with uncertainty for a while can lead to insights.",
        "When we're confused, our mind is often trying to process complex information. Would it help to list out what you know for sure?"
    ],
    'grateful': [
        "How wonderful that you're feeling grateful! Gratitude can be such a powerful emotion. What's bringing you joy today?",
        "That's beautiful! Practicing gratitude can really shift our perspective. Would you like to share what you're thankful for?",
        "Feeling grateful is a gift. It's lovely that you're taking time to acknowledge the good things in your life.",
        "Your gratitude is inspiring! These positive moments are worth celebrating and remembering.",
        "What a positive mindset! Gratitude has a way of multiplying - the more we notice, the more we find to appreciate."
    ],
    'excited': [
        "Your excitement is contagious! What's got you feeling so energized?",
        "How wonderful! Excitement like this deserves to be celebrated. Tell me more about what's making you feel this way!",
        "That's fantastic! Riding the wave of excitement can be such a joyful experience. What are you most looking forward to?",
        "I love your enthusiasm! These moments of pure excitement are precious. How are you planning to channel this energy?",
        "What amazing energy! It's beautiful to see you so excited. These are the moments that make life vibrant!"
    ],
    'overwhelmed': [
        "Feeling overwhelmed is so common in today's world. Let's try to break things down. What feels most urgent right now?",
        "When everything feels like too much, remember: you can only do one thing at a time. What's one small step you could take?",
        "Being overwhelmed is your mind's way of saying it needs a break. Can you take just 5 minutes to breathe and reset?",
        "I understand that feeling of everything piling up. Sometimes making a simple list can help us see things more clearly.",
        "Overwhelm often comes from looking at the whole mountain instead of the next step. What's the very next thing you need to do?"
    ],
    'hopeful': [
        "Hope is such a powerful feeling! What's inspiring this sense of possibility for you?",
        "It's wonderful to hear hopefulness in your words. Hope can be the light that guides us forward.",
        "That spark of hope is precious. What positive changes are you envisioning?",
        "Hope can be transformative. I'm glad you're feeling optimistic about the future!",
        "Your hopefulness is inspiring! Hold onto that feeling - it can carry you through challenges."
    ]
}

KEYWORDS = {
    'anxious': ['anxious', 'anxiety', 'worried', 'nervous', 'stressed', 'overwhelmed', 'panic', 'fear', 'scared', 'tense', 'restless', 'presentation', 'performance'],
    'sad': ['sad', 'depressed', 'crying', 'unhappy', 'down', 'miserable', 'heartbroken', 'grief', 'mourning', 'blue', 'bad', 'terrible', 'awful', 'horrible'],
    'lonely': ['lonely', 'alone', 'isolated', 'disconnected', 'friendless', 'abandoned', 'empty', 'solitary'],
    'angry': ['angry', 'mad', 'furious', 'irritated', 'frustrated', 'annoyed', 'rage', 'pissed', 'livid', 'resentful', 'dumb', 'stupid'],
    'tired': ['exhausted', 'tired', 'drained', 'burnt out', 'fatigue', 'weary', 'spent', 'depleted', 'worn out'],
    'confused': ['confused', 'lost', 'uncertain', 'mixed up', 'puzzled', 'bewildered', 'unclear', 'unsure', 'doubt'],
    'grateful': ['thankful', 'grateful', 'blessed', 'appreciate', 'fortunate', 'lucky', 'gratitude'],
    'excited': ['excited', 'thrilled', 'amazing', 'fantastic', 'wonderful', 'enthusiastic', 'pumped', 'ecstatic', 'elated'],
    'overwhelmed': ['overwhelmed', 'swamped', 'overloaded', 'too much', 'drowning', 'suffocating', 'cannot cope', 'not able', 'unable'],
    'hopeful': ['hopeful', 'optimistic', 'poking forward', 'better days', 'improving', 'faith']
}

# Words that should never be treated as a name when extracted from free text
DISALLOWED_NAMES = set(word for words in KEYWORDS.values() for word in words)
DISALLOWED_NAMES.update({
    'feeling','feel','good','bad','okay','ok','fine','well','great','here','there','today','tomorrow','yesterday',
    'presentation','stressed','anxious','worried','sad','angry','tired','confused','lonely','overwhelmed','excited',
    'happy','better','worse','hungry','sleepy','bored','scared','nervous','calm','busy','free','late','early',
    'human','person','someone','anyone','everybody','nobody','me','you','him','her','them','we','they',
    'sir','madam','buddy','bro','sis','friend','man','woman','boy','girl','dude','mate',
    'yes','no','maybe','sure','hello','hi','hey','thanks','thank','please'
})
DISALLOWED_NAMES.update({'little'})


def _user_key():
    """
    Generate a per-user key for in-memory context.

    Prefer an explicit user identifier from the body, but fall back to IP if needed.
    Supports both 'userId' (legacy) and 'user_id' (current Node backend).
    """
    body = request.get_json(silent=True) or {}
    uid = body.get('userId') or body.get('user_id')
    return str(uid) if uid else (request.headers.get('X-Forwarded-For') or request.remote_addr or 'anonymous')


def _record_emotion(user_key: str, emotion: str):
    ctx = conversation_context.setdefault(user_key, {'emotions': [], 'last_at': None})
    ctx['emotions'].append(emotion)
    if len(ctx['emotions']) > MAX_CONTEXT_EMOTIONS:
        ctx['emotions'] = ctx['emotions'][-MAX_CONTEXT_EMOTIONS:]
    ctx['last_at'] = datetime.utcnow()


def _personalize_prefix(user_key: str) -> str | None:
    """Generate personalized prefix based on user's conversation history"""
    ctx = conversation_context.get(user_key)
    if not ctx:
        return None
    
    # Include user's name if available
    name = ctx.get('name', '')
    name_prefix = f"{name}, " if name else ""
    
    emos = ctx.get('emotions', [])
    if len(emos) >= 3 and all(e in ('sad', 'anxious', 'lonely', 'angry', 'tired', 'overwhelmed') for e in emos[-3:]):
        return f"{name_prefix}I've noticed you've been having a tough time recently. Thank you for staying with me—let's take this one step at a time. "
    if emos and emos[-1] in ('hopeful', 'grateful', 'excited'):
        return f"{name_prefix}It's great to see these hopeful moments—it matters to acknowledge them. "
    return name_prefix if name_prefix else None


def _detect_intent(text: str) -> str | None:
    """Detect user intent from text using regex patternsositive', 'lo"""
    text_lower = text.lower()
    
    for intent, patterns in INTENT_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, text_lower, re.IGNORECASE):
                return intent
    return None


def _extract_user_name(text: str) -> str | None:
    """Extract user name from explicit patterns only (avoid 'I am feeling' → 'Feeling')."""
    text_l = text.lower()
    # Only accept explicit self-identification phrases
    patterns = [
        r"\bmy name is\s+([a-zA-Z][a-z]+)\b",
        r"\bcall me\s+([a-zA-Z][a-z]+)\b",
        r"\bname['']s\s+([a-zA-Z][a-z]+)\b"
    ]

    for pattern in patterns:
        match = re.search(pattern, text_l)
        if match:
            candidate = match.group(1)
            # Block common non-name words
            if candidate.lower() in DISALLOWED_NAMES:
                continue
            # Simple sanity: names typically aren't more than 20 chars
            if 1 < len(candidate) <= 20:
                return candidate.capitalize()
    return None


def _calculate_safety_score(text: str, sentiment_scores: dict) -> float:
    """Calculate safety score for DCIP (0.0 to 1.0, higher = more risk)"""
    safety_score = 0.0
    text_lower = text.lower()
    
    # Crisis keywords detection (high weight)
    crisis_matches = sum(1 for keyword in CRISIS_KEYWORDS if keyword in text_lower)
    if crisis_matches > 0:
        safety_score += min(0.8, crisis_matches * 0.3)
    
    # Negative sentiment threshold
    compound_score = sentiment_scores.get('polarity', 0)
    if compound_score < -0.5:
        safety_score += 0.3
    elif compound_score < -0.3:
        safety_score += 0.2
    
    # Subjectivity analysis
    subjectivity = sentiment_scores.get('subjectivity', 0)
    if subjectivity > 0.7:  # Highly subjective/emotional
        safety_score += 0.1
    
    return min(1.0, safety_score)


def _analyze_sentiment_advanced(text: str) -> dict:
    """Advanced sentiment analysis using multiple methods"""
    # VADER sentiment
    vader_scores = sia.polarity_scores(text)
    
    # TextBlob sentiment (if available)
    if TextBlob:
        blob = TextBlob(text)
        textblob_polarity = blob.sentiment.polarity
        textblob_subjectivity = blob.sentiment.subjectivity
        
        # Combined sentiment scores
        sentiment_scores = {
            'polarity': (vader_scores['compound'] + textblob_polarity) / 2,
            'subjectivity': textblob_subjectivity,
            'vader': vader_scores,
            'textblob': {'polarity': textblob_polarity, 'subjectivity': textblob_subjectivity}
        }
    else:
        # Fallback to VADER only
        sentiment_scores = {
            'polarity': vader_scores['compound'],
            'subjectivity': 0.5,  # Default subjectivity
            'vader': vader_scores,
            'textblob': {'polarity': vader_scores['compound'], 'subjectivity': 0.5}
        }
    
    return sentiment_scores


def _detect_intent_tags(text: str) -> list:
    """Detect multiple intent tags from text"""
    intent_tags = []
    text_lower = text.lower()
    
    # Check for specific negative phrases first
    negative_phrases = [
        'very bad', 'not able to', 'unable to', 'cannot perform', 'not performing',
        'feeling bad', 'doing bad', 'performing bad', 'not good at', 'struggling with'
    ]
    
    if any(phrase in text_lower for phrase in negative_phrases):
        intent_tags.append('sad')
        intent_tags.append('overwhelmed')
    
    for intent, patterns in INTENT_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, text_lower, re.IGNORECASE):
                if intent not in intent_tags:
                    intent_tags.append(intent)
    
    # Add emotional keywords
    for emotion, keywords in KEYWORDS.items():
        if any(keyword in text_lower for keyword in keywords):
            if emotion not in intent_tags:
                intent_tags.append(emotion)
    
    return intent_tags


def _handle_interactive_payload(payload: str, user_key: str) -> dict:
    """Handle interactive button payloads and return appropriate responses"""
    
    # Breathing exercise trigger
    if payload == 'start_breathing_exercise':
        return {
            'response': "Let's do a calming breathing exercise together. I'll guide you through it.",
            'sentiment': 'Neutral',
            'interactive_type': 'breathing_exercise',
            'breathing_config': {
                'inhale_duration': 4,
                'hold_duration': 4,
                'exhale_duration': 6,
                'cycles': 8,
                'instructions': "Breathe in slowly through your nose, hold gently, then exhale slowly through your mouth."
            }
        }
    
    # Grounding technique
    elif payload == 'grounding_technique':
        return {
            'response': "Let's try the 5-4-3-2-1 grounding technique. Look around and tell me:\n\n• 5 things you can see\n• 4 things you can touch\n• 3 things you can hear\n• 2 things you can smell\n• 1 thing you can taste\n\nTake your time with each one.",
            'sentiment': 'Neutral'
        }
    
    # Thought challenge
    elif payload == 'thought_challenge':
        return {
            'response': "Let's examine those anxious thoughts together. Ask yourself:\n\n• Is this thought realistic?\n• What evidence do I have for and against it?\n• What would I tell a friend in this situation?\n• What's the worst that could realistically happen?\n• How will this matter in 5 years?\n\nWhat comes up for you?",
            'sentiment': 'Neutral'
        }
    
    # Journaling prompt
    elif payload == 'journaling_prompt':
        return {
            'response': "Writing can help organize your thoughts. Try completing these sentences:\n\n• Right now I'm feeling...\n• What's making me feel this way is...\n• One thing I can control in this situation is...\n• Something I'm grateful for today is...\n\nTake as much time as you need.",
            'sentiment': 'Neutral'
        }
    
    # Self-compassion for sadness
    elif payload == 'self_compassion':
        return {
            'response': "Let's practice some self-compassion. Place your hand on your heart and say to yourself:\n\n'This is a moment of suffering. Suffering is part of life. May I be kind to myself in this moment.'\n\nRemember, you deserve the same kindness you'd show a good friend.",
            'sentiment': 'Neutral'
        }
    
    # Gratitude practice
    elif payload == 'gratitude_practice':
        return {
            'response': "Even in difficult times, small moments of gratitude can help. Can you think of:\n\n• One person you're grateful for\n• One small thing that went well today\n• One part of your body that's working well\n• One place that makes you feel peaceful\n\nWhat comes to mind?",
            'sentiment': 'Neutral'
        }
    
    # Default response for unknown payloads
    else:
        return {
            'response': "I understand you're looking for support. How are you feeling right now?",
            'sentiment': 'Neutral'
        }


# NEW API ENDPOINTS FOR COMPREHENSIVE SYSTEM

@app.route('/api/v1/chat/process', methods=['POST'])
def process_chat():
    """
    Core chat processing endpoint with NLP analysis and DCIP
    """
    try:
        data = request.get_json()
        if not data or 'message' not in data or 'user_id' not in data:
            return jsonify({'error': 'Message and user_id are required'}), 400

        user_id = data['user_id']
        message = data['message'].strip()
        user_key = _user_key()

        # Update stored name if user explicitly introduces themselves
        user_name = _extract_user_name(message)
        if user_name:
            ctx = conversation_context.setdefault(user_key, {'emotions': [], 'last_at': None})
            ctx['name'] = user_name
        
        if not message:
            return jsonify({'error': 'Message cannot be empty'}), 400

        # Advanced NLP Analysis
        sentiment_scores = _analyze_sentiment_advanced(message)
        intent_tags = _detect_intent_tags(message)
        
        # DCIP Logic - Calculate safety score
        safety_score = _calculate_safety_score(message, sentiment_scores)
        crisis_flag = safety_score > 0.8

        # Record a coarse emotion label for personalization
        emotion_label = None
        if crisis_flag:
            emotion_label = 'crisis'
        else:
            # Map intent tags / sentiment to a coarse emotion
            lowered_tags = [t.lower() for t in intent_tags]
            if 'anxiety' in lowered_tags or 'anxious' in lowered_tags:
                emotion_label = 'anxious'
            elif 'sadness' in lowered_tags or 'sad' in lowered_tags:
                emotion_label = 'sad'
            elif 'anger' in lowered_tags or 'angry' in lowered_tags:
                emotion_label = 'angry'
            elif 'lonely' in lowered_tags or 'loneliness' in lowered_tags:
                emotion_label = 'lonely'
            else:
                compound = sentiment_scores.get('polarity', 0)
                if compound > 0.1:
                    emotion_label = 'hopeful'
                elif compound < -0.1:
                    emotion_label = 'sad'
                else:
                    emotion_label = 'neutral'

        if emotion_label:
            _record_emotion(user_key, emotion_label)
        
        # Generate response based on analysis
        if crisis_flag:
            # Crisis messages stay deterministic and directive
            response_text = (
                "It sounds like you are in serious distress. Please know that help is available. "
                "For immediate support in India, you can connect with the National Suicide Prevention Helpline at 111. "
                "For specific support in Uttar Pradesh, you can call the State Mansik Swasthya helpline at 104. "
                "Please reach out for help."
            )
            sentiment = 'Crisis'
        else:
            # Primary path: use Gemini to generate an empathetic, contextual response
            try:
                analysis_summary = (
                    f"Sentiment polarity: {sentiment_scores.get('polarity', 0):.3f}\n"
                    f"Intent tags: {', '.join(intent_tags) if intent_tags else 'none'}\n"
                )

                prompt = (
                    "You are AuraBot, a caring mental health support companion.\n\n"
                    "Here is an analysis of the user's message:\n"
                    f"{analysis_summary}\n"
                    "User message:\n"
                    f"\"{message}\"\n\n"
                    "Respond with empathy, validation, and gentle, open-ended questions where appropriate. "
                    "Do NOT give medical diagnoses or medication advice. Keep the response focused, supportive, "
                    "and in plain, friendly language."
                )

                gen_response = genai_model.generate_content(
                    system_instruction=system_instruction,
                    prompt=prompt
                )

                # Some SDK versions use .text, others use .candidates; prefer .text when present
                response_text = getattr(gen_response, "text", None) or ""
                if not response_text and getattr(gen_response, "candidates", None):
                    # Fallback: concatenate first candidate's content if .text missing
                    try:
                        response_text = "".join(
                            part.text
                            for part in gen_response.candidates[0].content.parts
                            if hasattr(part, "text")
                        )
                    except Exception:
                        response_text = ""

                response_text = response_text.strip()

                # Fallback to template-based reply if generation failed or is empty
                if not response_text:
                    raise ValueError("Empty generative response")

                # Sentiment label (for storage/analytics only)
                compound_score = sentiment_scores['polarity']
                if compound_score > 0.05:
                    sentiment = 'Positive'
                elif compound_score < -0.05:
                    sentiment = 'Negative'
                else:
                    sentiment = 'Neutral'

            except Exception:
                # If Gemini fails for any reason, fall back to your existing rule-based responses
                message_lower = message.lower()
                response_found = False

                # Check for specific negative phrases first
                negative_phrases = [
                    'very bad', 'not able to', 'unable to', 'cannot perform', 'not performing',
                    'feeling bad', 'doing bad', 'performing bad', 'not good at', 'struggling with'
                ]

                if any(phrase in message_lower for phrase in negative_phrases):
                    response_text = random.choice(RESPONSES['sad'])
                    sentiment = 'Negative'
                    response_found = True

                # Check for specific negative keywords
                if not response_found:
                    for category, keywords in KEYWORDS.items():
                        if any(keyword in message_lower for keyword in keywords):
                            response_text = random.choice(RESPONSES[category])
                            sentiment = 'Negative' if category in ['anxious', 'sad', 'lonely', 'angry', 'tired', 'confused', 'overwhelmed'] else 'Positive'
                            response_found = True
                            break

                # If no keyword match, use sentiment analysis
                if not response_found:
                    compound_score = sentiment_scores['polarity']
                    if compound_score > 0.05:
                        sentiment = 'Positive'
                        response_text = random.choice(RESPONSES['positive'])
                    elif compound_score < -0.05:
                        sentiment = 'Negative'
                        response_text = random.choice(RESPONSES['negative_general'])
                    else:
                        sentiment = 'Neutral'
                        response_text = random.choice(RESPONSES['neutral'])

        # Apply personalized prefix (name + recent emotional pattern)
        prefix = _personalize_prefix(user_key) or ""
        response_text = prefix + response_text

        # Create session record
        session_data = {
            'user_id': user_id,
            'user_input': message,
            'chatbot_response': response_text,
            'sentiment_scores': sentiment_scores,
            'intent_tags': intent_tags,
            'safety_score': safety_score,
            'crisis_flag': crisis_flag,
            'timestamp': datetime.utcnow().isoformat()
        }
        
        # Generate session ID
        session_id = f"session_{user_id}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
        
        return jsonify({
            'response_text': response_text,
            'session_id': session_id,
            'crisis_flag': crisis_flag,
            'sentiment_scores': sentiment_scores,
            'intent_tags': intent_tags,
            'safety_score': safety_score,
            'session_data': session_data
        })
        
    except Exception as e:
        return jsonify({'error': f'Internal server error: {str(e)}'}), 500


@app.route('/api/v1/user/log_mood', methods=['POST'])
def log_mood():
    """
    Log user mood with timestamp
    """
    try:
        data = request.get_json()
        if not data or 'user_id' not in data or 'mood_level' not in data:
            return jsonify({'error': 'user_id and mood_level are required'}), 400

        user_id = data['user_id']
        mood_level = int(data['mood_level'])
        timestamp = data.get('timestamp', datetime.utcnow().isoformat())
        
        if not (1 <= mood_level <= 10):
            return jsonify({'error': 'mood_level must be between 1 and 10'}), 400

        # In production, this would update the user's mood_history in database
        mood_entry = {
            'mood_level': mood_level,
            'timestamp': timestamp,
            'notes': data.get('notes', '')
        }
        
        return jsonify({
            'success': True,
            'message': 'Mood logged successfully',
            'mood_entry': mood_entry
        })
        
    except Exception as e:
        return jsonify({'error': f'Internal server error: {str(e)}'}), 500


@app.route('/api/v1/user/mood_history', methods=['GET'])
def get_mood_history():
    """
    Retrieve mood history for user
    """
    try:
        user_id = request.args.get('user_id')
        if not user_id:
            return jsonify({'error': 'user_id is required'}), 400

        limit = int(request.args.get('limit', 30))
        
        # In production, this would fetch from database
        # For demo purposes, return mock data
        mood_history = [
            {
                'mood_level': random.randint(3, 8),
                'timestamp': (datetime.utcnow() - timedelta(days=i)).isoformat(),
                'notes': f'Day {i+1} mood entry'
            }
            for i in range(limit)
        ]
        
        return jsonify({
            'success': True,
            'user_id': user_id,
            'mood_history': mood_history,
            'total_entries': len(mood_history)
        })
        
    except Exception as e:
        return jsonify({'error': f'Internal server error: {str(e)}'}), 500


# LEGACY ENDPOINT (maintained for backward compatibility)
@app.route('/analyze', methods=['POST'])
def analyze_sentiment():
    """
    Enhanced analyze endpoint with support for:
    - Interactive elements and guided conversations
    - User name extraction and personalization
    - Conversation history context
    - Interactive payload handling
    - DCIP crisis detection
    """
    data = request.get_json()
    if not data or 'text' not in data:
        return jsonify({'error': 'Text for analysis is required'}), 400

    text = data['text'].strip()
    original_text = text
    text_lower = text.lower()
    user_key = _user_key()
    
    # Get conversation history if provided
    conversation_history = data.get('conversation_history', [])
    
    # Handle interactive payload (when user clicks a button)
    payload = data.get('payload')
    if payload:
        return jsonify(_handle_interactive_payload(payload, user_key))
    
    # Extract and store user name if mentioned
    user_name = _extract_user_name(text)
    if user_name:
        ctx = conversation_context.setdefault(user_key, {'emotions': [], 'last_at': None})
        ctx['name'] = user_name
        return jsonify({
            'response': f"Nice to meet you, {user_name}! I'm here to listen and support you. How are you feeling today?",
            'sentiment': 'Positive'
        })

    # CRITICAL: Crisis detection using DCIP
    safety_score = _calculate_safety_score(text, _analyze_sentiment_advanced(text))
    if safety_score > 0.8:
        _record_emotion(user_key, 'crisis')
        prefix = _personalize_prefix(user_key) or ""
        return jsonify({
            'response': prefix + "It sounds like you are in serious distress. Please know that help is available. For immediate support in India, you can connect with the National Suicide Prevention Helpline at 111. For specific support in Uttar Pradesh, you can call the State Mansik Swasthya helpline at 104. Please reach out for help.",
            'sentiment': 'Crisis',
            'safety_score': safety_score
        })

    # Check for specific intents that trigger interactive responses
    detected_intent = _detect_intent(text)
    if detected_intent and detected_intent in INTERACTIVE_RESPONSES:
        _record_emotion(user_key, detected_intent)
        interactive_response = INTERACTIVE_RESPONSES[detected_intent]
        prefix = _personalize_prefix(user_key) or ""
        
        return jsonify({
            'response': prefix + interactive_response['response'],
            'sentiment': 'Neutral',
            'interactive_elements': interactive_response['interactive_elements']
        })

    # Enhanced keyword detection for more specific advice
    response_found = False
    
    # Check for specific negative phrases first
    negative_phrases = [
        'very bad', 'not able to', 'unable to', 'cannot perform', 'not performing',
        'feeling bad', 'doing bad', 'performing bad', 'not good at', 'struggling with'
    ]
    
    if any(phrase in text_lower for phrase in negative_phrases):
        _record_emotion(user_key, 'sad')
        prefix = _personalize_prefix(user_key) or ""
        response_text = prefix + random.choice(RESPONSES['sad'])
        return jsonify({
            'response': response_text, 
            'sentiment': 'Negative'
        })
    
    for category, keywords in KEYWORDS.items():
        if any(keyword in text_lower for keyword in keywords):
            _record_emotion(user_key, category)
            prefix = _personalize_prefix(user_key) or ""
            response_text = prefix + random.choice(RESPONSES[category])
            return jsonify({
                'response': response_text, 
                'sentiment': 'Negative' if category in ['anxious', 'sad', 'lonely', 'angry', 'tired', 'confused', 'overwhelmed'] else 'Positive'
            })

    # Fallback to general sentiment analysis
    sentiment_score = sia.polarity_scores(text)['compound']

    if sentiment_score > 0.05:
        sentiment = 'Positive'
        cat = 'positive'
    elif sentiment_score < -0.05:
        sentiment = 'Negative'
        cat = 'negative_general'
    else:
        sentiment = 'Neutral'
        cat = 'neutral'

    # Record coarse emotion label
    _record_emotion(user_key, cat)
    prefix = _personalize_prefix(user_key) or ""
    response_text = prefix + random.choice(RESPONSES[cat])

    return jsonify({
        'response': response_text,
        'sentiment': sentiment
    })


@app.route('/api/chat', methods=['POST'])
def chat():
    data = request.json
    user_message = data.get('message', '')
    conversation_history = data.get('history', '')

    # Check for crisis keywords before proceeding with Gemini
    if check_for_crisis(user_message):
        return jsonify({
            'isCrisis': True,
            'response': 'I am very concerned to hear that... Please know there is immediate help available. You can connect with someone at [Indian Crisis Hotline, e.g., Vandrevala Foundation] at [Phone Number].'
        })

    # Construct enhanced prompt with deeper engagement
    user_emotion = data.get('emotion', 'neutral')
    formatted_message = (
        f"[User's detected emotion: '{user_emotion}']\n"
        f"Conversation History:\n{conversation_history}\n"
        "Current User Message: '{user_message}'\n"
        "Respond as AuraBot with empathy and understanding. Encourage the user to share more or reflect."
    )

    # Generate a response using Gemini
    response = genai_model.generate_content(
        system_instruction=system_instruction,
        prompt=formatted_message
    )

    # Check safety of the response
    if response.safetyRatings is None or not is_safe(response.safetyRatings):
        return jsonify({
            'isCrisis': False,
            'response': 'I am here for you. Let’s take a moment to pause and breathe together.'
        })

    return jsonify({
        'isCrisis': False,
        'response': response.text
    })

# Example function for checking for crisis keywords
def check_for_crisis(message):
    crisis_keywords = ['suicide', 'kill myself', 'no reason to live', 'hopeless']
    return any(keyword in message.lower() for keyword in crisis_keywords)

# Placeholder function for safety checks
def is_safe(safety_ratings):
    # Implement logic to determine if the response is safe
    # Return True if safe, False otherwise
    return True


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)