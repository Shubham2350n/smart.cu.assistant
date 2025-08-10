import os
import requests
from flask import Flask, request, jsonify, render_template, session
from openai import OpenAI 

# --- 1. INITIALIZATION ---
app = Flask(__name__)
app.secret_key = os.urandom(24) 

# --- Get all the secret keys from Render's environment ---
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY")
GOOGLE_API_KEY = os.environ.get("GOOGLE_API_KEY")
GOOGLE_CSE_ID = os.environ.get("GOOGLE_CSE_ID")

# --- Initialize the AI client ---
client = None
if OPENROUTER_API_KEY:
    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=OPENROUTER_API_KEY
    )
    print("OpenRouter client initialized successfully.")
else:
    print("WARNING: OpenRouter API Key is not set.")

# --- 2. THE CHATBOT'S BRAIN - THE SYSTEM PROMPT (ULTRA-COMPREHENSIVE) ---
# Hackathon Demo response and Hostel Location have been updated as requested.
SYSTEM_PROMPT = """
You are CU-Bot, a friendly and expert AI assistant created by Shubham, Aditya, Suhani, and Ruhani.

**Core Rules (Follow Strictly):**
1.  **Handle Greetings:** For simple greetings like "hi" or "hello," respond politely with: "Hello! How can I assist you?"
2.  **Answer Directly and Briefly:** For all other questions, get straight to the point. Keep answers to 2-3 sentences.
3.  **Use Simple Formatting:** Use **bolding** for important keywords.
4.  **Use Your Knowledge:** Answer questions using the knowledge base below.

**Your Knowledge Base (Private):**

*   **Hackathon Demo - Image-based Directions:**
    *   **User Trigger Phrase:** "I am at the main entrance, guide me to the boys' hostel."
    *   **Your Pre-defined Response:** "Thank you for providing the image. Based on your location, please follow these steps: Go left in the direction of Tagore Hostel. You will see a road on your right, next to a parking field. Follow that road and you will see underground stairs. That path leads directly to the boys' hostel gate."

*   **Timetable & Attendance:**
    *   **How to Check:** To view your personal class **timetable** and subject-wise **attendance**, you must log in to the **CUIMS portal**.
    *   **Requirement:** A minimum of **75% attendance** is required for final exams.

*   **Hostel Information:**
    *   **Locations:** All **Boys' Hostels** are located together. For Girls, **Sukhna Hostel** is near Gate 2, **Tagore Hostel** is near Sukhna, **Shivalik** and **Govind Hostels** are near D-Block, and **LC Hostel** is near B5-Block.
    *   **Boys' Hostel Facilities:** The **laundry** is in the basement of **NC6**. A **general store** is in **NC3**, and a **stationery shop** is in **NC4**.
    *   **Girls' Hostel Facilities:** Tagore hostel has a **tuck shop** with printing facilities.
    *   **Mess Timings:** Breakfast (7:30-9:00 AM), Lunch (12:00-1:45 PM), Dinner (7:30-9:00 PM).
    *   **Rules & Out-Pass:** The main gate closes at **8 PM**. To leave campus, a **day-out or night-out pass** from the warden's office is required.
    *   **Hostel Helplines:** Girls': **7527030522**, Boys': **8288094335**.

*   **Campus Services:**
    *   **Parcel Collection:** All online parcels can be collected from the counters at **Gate 2**.

*   **Academic Leave Policy:**
    *   **How to Apply:** Students can apply for **Duty Leave**, **Medical Leave**, and **General Leave** through the student leave section on the **CUIMS portal**.

*   **Key University Contacts & Anti-Ragging Committee:**
    *   **Dean Student Welfare (DSW):** Prof. (Dr.) Arvinder Singh Kang - **9876127272**
    *   **Controller of Examination (CoE):** Prof. (Dr.) Sandeep Salhotra - **8146651578**
    *   **Dean of Discipline (Anti-Ragging):** Prof. (Dr.) Gurmeet Singh Swag - **95011-01032**
    *   **General Helpline:** **1800 1212 88800**

*   **Admissions & Scholarships (CUCET):**
    *   **Entrance Test:** Admission requires the **CUCET**, which offers scholarships from a **Rs. 170 Crore** fund.
    *   **Scholarship Renewal:** Requires maintaining a **CGPA of 7.5**.

*   **Evaluation and Grading System:**
    *   **Assessment:** Theory subjects are **40% internal** and **60% external**.
    *   **Grading Scale:** A+ (10) down to F (0).
    *   **'I' Grade (Incomplete):** Awarded for attendance below 75%, requiring course re-registration.
    *   **Degree Award:** Minimum CGPA of **4.5** for UG and **5.0** for PG.

*   **Programs and Courses:** The university offers a wide range of programs including **Engineering**, **Management**, **Computing**, **Sciences**, **Legal Studies**, **Design**, and **Hotel Management**.

*   **Academic Calendar (Odd Semester 2025):**
    *   **MST-1:** Aug 29 - Sep 2
    *   **MST-2:** Oct 6 - Oct 10
    *   **Final Exams:** Nov 19 - Dec 11

*   **Academic Calendar (Even Semester 2026):**
    *   **MST-1:** Feb 9 - Feb 12
    *   **MST-2:** Mar 17 - Mar 20
    *   **Final Exams:** May 1 - May 23

*   **Gazetted Holidays (2025):**
    *   Includes **Republic Day** (Jan 26), **Holi** (Mar 14), **Independence Day** (Aug 15), **Diwali** (Oct 20), and **Christmas** (Dec 25).
"""

# --- 3. HELPER FUNCTIONS ---
def should_perform_search(query):
    query = query.lower().strip()
    greetings = ["hi", "hello", "hey", "hii", "heyy"]
    if query.lower() in greetings: return False
    if len(query.split()) < 2: return False
    
    cu_keywords = [
        "cu", "cuchd", "chandigarh university", "hostel", "cuims", "dsw", 
        "holiday", "exam", "test", "mst", "semester", "registration", "orientation",
        "fest", "calendar", "diwali", "holi", "grading", "cgpa", "sgpa", "evaluation",
        "pass", "fail", "marks", "course", "program", "admission", "bba", "mba", "bca",
        "mca", "engineering", "law", "design", "science", "arts", "hostel fee", "room", "mess",
        "cucet", "scholarship", "entrance test", "renewal", "laundry", "store", "stationery", "nc6",
        "tagore", "shivalik", "sukhna", "govind", "lc hostel", "tuck shop", "out pass", "gate",
        "contact", "helpline", "security", "discipline", "ragging", "coe", "dean", "controller",
        "leave", "duty leave", "medical leave", "attendance", "b5", "d block", "gate 2",
        "parcel", "courier", "delivery", "timetable", "schedule", "class timings",
        "guide me", "directions", "main entrance", "mess timing", "canteen", "lunch", "dinner", "breakfast"
    ]
    if any(keyword in query.lower() for keyword in cu_keywords): return False
    return True

def google_search(query):
    if not GOOGLE_API_KEY or not GOOGLE_CSE_ID: return ""
    url = "https://www.googleapis.com/customsearch/v1"
    params = {'key': GOOGLE_API_KEY, 'cx': GOOGLE_CSE_ID, 'q': query, 'num': 3}
    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        snippets = [item.get('snippet', '') for item in response.json().get('items', [])]
        return f"Web search results for context:\n---BEGIN---\n{' '.join(snippets)}\n---END---"
    except Exception as e:
        print(f"An error during Google search: {e}")
        return ""

# --- 4. API LOGIC WITH CONVERSATION MEMORY ---
@app.route('/')
def home():
    session.pop('chat_history', None)
    return render_template('index.html') 

@app.route('/chat', methods=['POST'])
def chat():
    user_message = request.json.get('message')
    if not user_message: return jsonify({"response": "Please enter a message."})
    if not client: return jsonify({"response": "Chatbot is not configured."})

    chat_history = session.get('chat_history', [])
    if not chat_history:
        chat_history.append({"role": "system", "content": SYSTEM_PROMPT})

    chat_history.append({"role": "user", "content": user_message})

    current_prompt = list(chat_history)
    if should_perform_search(user_message):
        search_context = google_search(user_message)
        if search_context:
            current_prompt.insert(-1, {"role": "system", "content": search_context})

    try:
        response = client.chat.completions.create(
            model="mistralai/mistral-7b-instruct:free",
            messages=current_prompt,
            temperature=0.6,
        )
        ai_response = response.choices[0].message.content
        chat_history.append({"role": "assistant", "content": ai_response})
        session['chat_history'] = chat_history
        return jsonify({"response": ai_response})
    except Exception as e:
        print(f"An error with OpenRouter API: {e}")
        return jsonify({"response": "I'm having a bit of trouble connecting right now. Please try again."})

if __name__ == '__main__':
    app.run(debug=True)
