import streamlit as st
import requests
from textblob import TextBlob
import plotly.express as px
from collections import Counter
import string
from newspaper import Article
from bs4 import BeautifulSoup

# API Key
api_key = "00a4f8496cc9499284d2cc66e2107b11"  # Replace with your NewsAPI key

# Custom tokenizer
def custom_tokenize(text):
    # Split text into words based on spaces and punctuation
    tokens = text.translate(str.maketrans("", "", string.punctuation)).split()
    return [token.lower() for token in tokens if token]

# Custom stopword remover
def remove_stopwords(tokens):
    # Define a basic list of stopwords
    stop_words = {
        "a", "an", "the", "and", "or", "but", "if", "while", "is", "are", "was", "were", "be", "been", "being",
        "have", "has", "had", "do", "does", "did", "of", "on", "in", "to", "with", "for", "from", "by", "about",
        "as", "at", "into", "over", "under", "above", "below", "this", "that", "these", "those", "it", "its",
        "they", "them", "their", "we", "us", "our", "you", "your", "he", "him", "his", "she", "her", "hers",
        "i", "me", "my", "mine", "not", "no", "yes", "all", "any", "some", "few", "many", "most", "more", "less"
    }
    return [token for token in tokens if token not in stop_words]

# Custom summarization function
def summarize_text(text, num_sentences=3, max_words=60):
    # Split text into sentences
    sentences = text.split(". ")
    if len(sentences) <= num_sentences:
        truncated_text = " ".join(text.split()[:max_words])
        return truncated_text.capitalize() + "." if not truncated_text.endswith(".") else truncated_text

    # Tokenize words and remove stopwords
    tokens = custom_tokenize(text)
    filtered_tokens = remove_stopwords(tokens)

    # Calculate word frequencies
    word_frequencies = Counter(filtered_tokens)

    # Rank sentences by word frequency
    sentence_scores = {}
    for sentence in sentences:
        sentence_tokens = custom_tokenize(sentence)
        for word in sentence_tokens:
            if word in word_frequencies:
                sentence_scores[sentence] = sentence_scores.get(sentence, 0) + word_frequencies[word]

    # Select top sentences
    ranked_sentences = sorted(sentence_scores, key=sentence_scores.get, reverse=True)
    summary = ". ".join(ranked_sentences[:num_sentences])

    # Truncate the summary to max_words
    summary_words = summary.split()
    if len(summary_words) > max_words:
        summary = " ".join(summary_words[:max_words])

    # Ensure the summary starts with a capital letter and ends with a full stop
    summary = summary.capitalize()
    if not summary.endswith("."):
        summary += "."
    return summary

# Function to preprocess and summarize content
def preprocess_and_summarize(content, num_sentences=3, max_words=60):
    # Preprocess the content
    tokens = custom_tokenize(content)  # Tokenize the content
    filtered_tokens = remove_stopwords(tokens)  # Remove stopwords

    # Reconstruct the preprocessed text
    preprocessed_text = " ".join(filtered_tokens)

    # Summarize the preprocessed text
    summary = summarize_text(preprocessed_text, num_sentences=num_sentences, max_words=max_words)
    return summary

# Function to fetch latest news
def fetch_latest_news(api_key):
    url = f"https://newsapi.org/v2/top-headlines?country=us&apiKey={api_key}"
    response = requests.get(url).json()
    if response.get("articles"):
        return response["articles"][:5]  # Return the top 5 articles
    return []

# Function to fetch full article content using newspaper3k
def fetch_full_content(article_url):
    try:
        article = Article(article_url)
        article.download()
        article.parse()
        return article.text
    except Exception as e:
        return None  # Return None if fetching fails

# Streamlit interface
st.title("Real-Time News Summarizer and Sentiment Tracker")

# Search for news by topic
st.subheader("Search News by Topic")
topic = st.text_input("Enter a topic to fetch news:")

# Initialize session state for search
if "search_performed" not in st.session_state:
    st.session_state.search_performed = False

if st.button("Fetch News"):
    # Set the search flag to True
    st.session_state.search_performed = True

    # Fetch news articles
    url = f"https://newsapi.org/v2/everything?q={topic}&apiKey={api_key}"
    response = requests.get(url).json()

    if response.get("articles"):
        articles = response["articles"]
        summaries = []
        sentiments = {"Positive": 0, "Negative": 0, "Neutral": 0}

        for article in articles[:5]:  # Limit to 5 articles for simplicity
            title = article["title"]
            published_at = article["publishedAt"]
            image_url = article["urlToImage"]
            article_url = article["url"]

            # Fetch full content using newspaper3k
            full_content = fetch_full_content(article_url)
            if full_content:
                summary = preprocess_and_summarize(full_content)  # Preprocess and summarize the full content
            else:
                summary = preprocess_and_summarize(article["content"] or "")  # Fallback to NewsAPI content

            # Sentiment analysis
            sentiment = TextBlob(summary).sentiment.polarity
            if sentiment > 0:
                sentiment_label = "Positive"
            elif sentiment < 0:
                sentiment_label = "Negative"
            else:
                sentiment_label = "Neutral"
            sentiments[sentiment_label] += 1

            # Display article
            st.subheader(f"[{title}]({article_url})")
            st.write(f"Published At: {published_at}")
            col1, col2 = st.columns([3, 1])
            with col1:
                st.write(summary)  # Display the summary
                st.write(f"Sentiment: {sentiment_label}")
            with col2:
                if image_url:
                    st.image(image_url)  # Removed use_container_width

        # Sentiment visualization
        fig = px.bar(x=list(sentiments.keys()), y=list(sentiments.values()), labels={"x": "Sentiment", "y": "Count"})
        st.plotly_chart(fig)
    else:
        st.error("No articles found. Try a different topic.")

# Display latest news only if no search has been performed
if not st.session_state.search_performed:
    st.subheader("Latest News")
    if "latest_news" not in st.session_state:
        st.session_state.latest_news = fetch_latest_news(api_key)

    if st.button("Refresh"):
        st.session_state.latest_news = fetch_latest_news(api_key)

    for article in st.session_state.latest_news:
        title = article["title"]
        published_at = article["publishedAt"]
        image_url = article["urlToImage"]
        article_url = article["url"]

        # Fetch full content using newspaper3k
        full_content = fetch_full_content(article_url)
        if full_content:
            summary = preprocess_and_summarize(full_content)  # Preprocess and summarize the full content
        else:
            summary = preprocess_and_summarize(article["content"] or "")  # Fallback to NewsAPI content

        # Display article
        st.subheader(f"[{title}]({article_url})")
        st.write(f"Published At: {published_at}")
        col1, col2 = st.columns([3, 1])
        with col1:
            st.write(summary)  # Display the summary of the news
        with col2:
            if image_url:
                st.image(image_url)  # Removed use_container_width