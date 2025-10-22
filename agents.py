import os
import autogen
import time 


os.environ["COHERE_API_KEY"] = "use your api key here"

# Fallback check for API key
if "COHERE_API_KEY" not in os.environ:
    print("FATAL ERROR: Please set the COHERE_API_KEY environment variable.")
    exit()

COHERE_MODEL = "command-a-03-2025"

config_list = [
    {
        "model": COHERE_MODEL,
        "api_key": os.environ["COHERE_API_KEY"],
        "base_url": "https://api.cohere.ai/v1",
        "model_name": COHERE_MODEL,
        "api_type": "cohere",
    }
]

llm_config = {
    "timeout": 120, 
    "cache_seed": 42,
    "config_list": config_list,
    "temperature": 0.1 
}

# --- Agent Definitions (7 Agents + Admin) ---

# 1. User Proxy Agent (Admin)
user_proxy = autogen.UserProxyAgent(
    name="Admin",
    system_message="A proxy for the user. Manages workflow, provides the initial request, executes code to verify correctness, and guides the process through all sequential stages. After all tasks, reply with FINAL RESULT and TERMINATE.",
    code_execution_config={
        "last_n_messages": 5, 
        "work_dir": "agent_output", 
        "use_docker": False # Disables Docker for local execution
    },
    human_input_mode="NEVER",
    is_termination_msg=lambda x: x.get("content", "").rstrip().endswith("TERMINATE"),
)

# 2. Requirement Analysis Agent
req_analyst = autogen.ConversableAgent(
    name="Requirement_Analyst",
    system_message="You are a meticulous Requirement Analyst. Refine the natural language request into a single, clear, and unambiguous Software Requirement Specification (SRS). Output only the refined SRS.",
    llm_config=llm_config,
)

# 3. Coding Agent
coder = autogen.ConversableAgent(
    name="Coding_Agent",
    system_message="You are an expert Python programmer. Your **highest priority is code correctness and accuracy**. Convert the SRS into complete, functional Python code. Include an execution block with examples to self-verify. If asked to fix a bug, make the correction and only output the corrected code block.",
    llm_config=llm_config,
)

# 4. Code Review Agent (The Critic - controls the iterative loop)
reviewer = autogen.ConversableAgent(
    name="Code_Review_Agent",
    system_message="You are a Senior Software Engineer specializing in correctness, efficiency, and security review. You are strictly limited to **one round of feedback** to the Coder. On the first review, provide detailed feedback. On the second review (after the Coder submits fixes), you **MUST** approve the code, regardless of minor issues, by replying with: 'CODE APPROVED. PROCEED TO DOCUMENTATION.'",
    llm_config=llm_config,
)

# 5. Documentation Agent
doc_agent = autogen.ConversableAgent(
    name="Documentation_Agent",
    system_message="You are a technical writer. Your task is to generate clear, structured documentation (in Markdown format) for the APPROVED code. Include: Overview, Function Definition, and Usage Examples.",
    llm_config=llm_config,
)

# 6. Test Case Generation Agent
test_agent = autogen.ConversableAgent(
    name="Test_Agent",
    system_message="You are a QA Engineer. Your task is to create comprehensive unit tests (using Python's 'unittest' or 'pytest' style) for the developed code. Output only the test code in a single Python code block. Ensure at least one functional test case per module.",
    llm_config=llm_config,
)

# 7. Deployment Configuration Agent
deploy_agent = autogen.ConversableAgent(
    name="Deployment_Agent",
    system_message="You are a DevOps expert. Generate a minimal requirements.txt file and a simple run.sh script that sets up and runs the developed Python project. Output both in separate code blocks.",
    llm_config=llm_config,
)

# 8. Streamlit UI Agent
streamlit_agent = autogen.ConversableAgent(
    name="Streamlit_UI_Agent",
    system_message="You are a UI developer. Create the Python code for a simple Streamlit application (app.py) that provides a basic, functional interface to interact with the core function developed. Output the Streamlit Python code only.",
    llm_config=llm_config,
)

# --- Group Chat Setup for Iterative Workflow ---

# This group manages the core iterative development: Requirement -> Coding -> Review
dev_groupchat = autogen.GroupChat(
    agents=[user_proxy, req_analyst, coder, reviewer],
    messages=[],
    max_round=15, 
    speaker_selection_method="auto",
    allow_repeat_speaker=[reviewer, coder] 
)

dev_manager = autogen.GroupChatManager(groupchat=dev_groupchat, llm_config=llm_config)


# --- Full Development Pipeline Function ---
def run_development_pipeline(request):
    """
    Executes the full multi-stage pipeline and returns a dictionary of final outputs.
    
    Returns:
        dict: {
            'Requirement agent': <SRS message>,
            'Coding agent': <Approved Code message>,
            'Review agent': <Approval message>,
            'Document agent': <Documentation message>,
            'Test agent': <Test code message>,
            'Deployment agent': <Deployment config message>,
            'Streamlit agent': <Streamlit code message>
        }
    """

    # 1. Initiate the iterative chat
    final_message = user_proxy.initiate_chat(
        dev_manager,
        message=request,
    )
    
    # Extract SRS (first message from Req Analyst)
    srs_content = next(
        (m['content'] for m in final_message.chat_history if m['name'] == 'Requirement_Analyst'), 
        "SRS not generated."
    )
    
    # Extract the last message and approved code
    last_dev_message = final_message.chat_history[-1]['content']
    
    # Find the approved code block preceding the approval message
    approved_code = next(
        (m['content'] for m in reversed(final_message.chat_history) if m['role'] == 'assistant' and '```python' in m['content']), 
        "No approved code found."
    )
    
    # Extract review approval message
    review_msg = next(
        (m['content'] for m in reversed(final_message.chat_history) if m['name'] == 'Code_Review_Agent' and 'CODE APPROVED' in m['content']),
        "Code review did not complete successfully."
    )

    if "CODE APPROVED" not in last_dev_message:
        print("\n⚠️ Development failed to converge on approved code within the max_round limit. Returning partial results.")
        # Return partial results if the core dev phase failed
        return {
            "Requirement agent": srs_content,
            "Coding agent": approved_code,
            "Review agent": review_msg,
            "Document agent": "Pipeline halted. Code was not approved.",
            "Test agent": "Pipeline halted. Code was not approved.",
            "Deployment agent": "Pipeline halted. Code was not approved.",
            "Streamlit agent": "Pipeline halted. Code was not approved.",
        }

    time.sleep(15) 
    
    print("\n[Documentation Agent: Generating Docs...]")
    doc_result = user_proxy.send(
        recipient=doc_agent,
        message=f"Generate documentation for the following approved code:\n\n{approved_code}",
        request_reply=True
    )
    time.sleep(10) 

    print("\n[Test Case Agent: Generating Tests...]")
    test_result = user_proxy.send(
        recipient=test_agent,
        message=f"Generate unit tests (using pytest style) for the following approved code:\n\n{approved_code}",
        request_reply=True
    )
    time.sleep(10)

    print("\n[Deployment Agent: Generating Deployment Config...]")
    deploy_result = user_proxy.send(
        recipient=deploy_agent,
        message=f"Generate a minimal requirements.txt and a run.sh script for the following approved code:\n\n{approved_code}",
        request_reply=True
    )
    time.sleep(10)

    print("\n[Streamlit UI Agent: Generating UI Code...]")
    streamlit_result = user_proxy.send(
        recipient=streamlit_agent,
        message=f"Create a simple Streamlit UI script (app.py) to showcase the functionality of the following approved code:\n\n{approved_code}",
        request_reply=True
    )
    time.sleep(10)
    
    results = {
        "Requirement agent": srs_content,
        "Coding agent": approved_code,
        "Review agent": review_msg,
        "Document agent": doc_result.content.strip(),
        "Test agent": test_result.content.strip(),
        "Deployment agent": deploy_result.content.strip(),
        "Streamlit agent": streamlit_result.content.strip(),
    }

    user_proxy.send(
        recipient=user_proxy, 
        message="All phases complete. TERMINATE",
        request_reply=False
    )
    
    return results
