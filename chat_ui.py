import streamlit as st
import pandas as pd
import os
import uuid
from app import get_vectorstore  # Import the function to get your vectorstore
vs = get_vectorstore()
from langchain_ollama import ChatOllama
from dotenv import load_dotenv
load_dotenv()

# Constants
CSV_FILE = "data/chat_history.csv"
MODEL_NAME = "gpt-3.5"  # Replace with your desired model name

# Set up page
st.set_page_config(page_title="AutoMate", layout="wide")
st.title("💬 AutoMate")

# Initialize session state
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
if "chat_title" not in st.session_state:
    st.session_state.chat_title = None

# Load or create history
def load_history():
    if os.path.exists(CSV_FILE):
        return pd.read_csv(CSV_FILE)
    else:
        return pd.DataFrame(columns=["SessionID", "Role", "Content", "Title"])

def save_message(session_id, role, content, title):
    new_msg = pd.DataFrame([{
        "SessionID": session_id,
        "Role": role,
        "Content": content,
        "Title": title or "Untitled Chat"
    }])
    new_msg.to_csv(CSV_FILE, mode='a', header=not os.path.exists(CSV_FILE), index=False)

def delete_chat(session_id):
    """Delete all messages belonging to a session from CSV"""
    if os.path.exists(CSV_FILE):
        df = pd.read_csv(CSV_FILE)
        df = df[df["SessionID"] != session_id]  # keep everything except that session
        df.to_csv(CSV_FILE, index=False)  # overwrite file

def start_new_chat():
    """Function to start a new chat session"""
    st.session_state.session_id = str(uuid.uuid4())
    st.session_state.chat_title = None
    st.rerun()

# Sidebar: Show past chat titles and allow selection
with st.sidebar:
    st.markdown("### 🗂️ Past Chats")

    # Input for Confluence URLs
    st.markdown("---")
    st.markdown("### 🔗 Load Confluence URLs")
    confluence_urls = st.text_area(
        "Enter one or more Confluence URLs (one per line):",
        value="",
        key="confluence_urls_input"
    )
    if st.button("Load & Index URLs", key="load_confluence_btn", use_container_width=True):
        from loader import ConfluenceWebLoader, SimpleDocument
        url_list = [u.strip() for u in confluence_urls.splitlines() if u.strip()]
        if url_list:
            loader = ConfluenceWebLoader(url_list)
            docs = loader.load()
            # Add to vectorstore
            retriever = vs.as_retriever()
            texts = [doc.page_content for doc in docs]
            metadatas = [doc.metadata for doc in docs]
            if texts:
                vs.add_texts(texts, metadatas=metadatas)
                st.success(f"Indexed {len(texts)} new document(s)!")
            else:
                st.warning("No valid documents loaded.")
        else:
            st.warning("Please enter at least one valid URL.")

    st.markdown("---")
    # Start new chat button - placed at the top
    if st.button("➕ Start New Chat", key="new_chat_btn", use_container_width=True):
        start_new_chat()
    
    st.markdown("---")  # Separator line
    
    # Load and display past chats
    all_history = load_history()
    
    if not all_history.empty:
        # Get unique sessions with their titles
        session_titles = all_history.groupby('SessionID')['Title'].first().reset_index()
        session_titles = session_titles.sort_values('SessionID', ascending=False)  # Most recent first
        
        # Create a mapping for display
        session_options = {}
        for _, row in session_titles.iterrows():
            sid = row['SessionID']
            title = row['Title'] if pd.notna(row['Title']) and row['Title'] else "Untitled Chat"
            # Truncate long titles for display
            display_title = title[:30] + "..." if len(title) > 30 else title
            session_options[display_title] = sid
        
        # Show past chats as clickable buttons or delete
        st.markdown("**Previous Conversations:**")
        
        for display_title, session_id in session_options.items():
            col1, col2 = st.columns([4, 1])
            with col1:
                if st.button(display_title, key=f"chat_{session_id}", use_container_width=True):
                    st.session_state.session_id = session_id
                    actual_title = session_titles[session_titles['SessionID'] == session_id]['Title'].iloc[0]
                    st.session_state.chat_title = actual_title if pd.notna(actual_title) else None
                    st.rerun()
            with col2:
                if st.button("🗑️", key=f"delete_{session_id}"):
                    delete_chat(session_id)
                    if st.session_state.session_id == session_id:  # if current chat deleted
                        start_new_chat()
                    st.rerun()
    else:
        st.markdown("*No previous chats found*")

# Load current session history
history_df = load_history()
session_history = history_df[history_df["SessionID"] == st.session_state.session_id]

# Display current session info
if st.session_state.chat_title:
    st.markdown(f"**Current Chat:** {st.session_state.chat_title}")
else:
    st.markdown("**New Chat Session**")

# Display chat history
for _, row in session_history.iterrows():
    with st.chat_message(row["Role"]):
        st.markdown(row["Content"])

# Chat input
user_input = st.chat_input("Ready to help...")

if user_input:
    # Set title from first user message if not already set
    if st.session_state.chat_title is None:
        st.session_state.chat_title = user_input[:50]

    # Display user message immediately
    with st.chat_message("user"):
        st.markdown(user_input)

    # Save user message
    save_message(st.session_state.session_id, "user", user_input, st.session_state.chat_title)

    # Generate response
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            # Retrieve relevant documents
            retriever = vs.as_retriever(search_kwargs={"k": 4})
            hits = retriever.get_relevant_documents(user_input)
            context = "\n\n".join([h.page_content for h in hits])

            # Create prompt
            prompt = f"""You are a Confluence documentation assistant.

Use ONLY the context to answer the question.
Do not summarize.  
If the context contains step-by-step instructions, reproduce every step exactly as it appears in the context. 
Do not summarize, shorten, or paraphrase. 
Keep all numbering, bullets, and details exactly as in the source.
If the steps are incomplete in the context, say: "The steps are incomplete in the provided document."
- Do NOT use outside knowledge.  
- If the context does not contain enough information, reply exactly with:  
  "I dont know."  

Make sure your answer is based 100% on the given context.  
Combine information from multiple chunks if needed."

Context:
{context}

Question: {user_input}
Answer:"""

            # Call LLM
            llm = ChatOllama(
                model=MODEL_NAME,
                temperature=0
            )
            response = llm.invoke(prompt)
            
            # Display and save assistant response
            st.markdown(response.content)
            save_message(st.session_state.session_id, "assistant", response.content, st.session_state.chat_title)
            

