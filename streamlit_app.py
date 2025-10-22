import streamlit as st
import time
from agents import run_development_pipeline


def mock_pipeline(request):
    mock_results = {
        "Requirement agent": "SRS: The system must provide a Python function named `sort_dict_by_value` that accepts a dictionary and returns a list of tuples (key, value) sorted in ascending order by the value.",
        "Coding agent": """
```python
def sort_dict_by_value(data_dict):
    # Sorts the dictionary items (key-value pairs) based on the value (index 1 of the tuple)
    return sorted(data_dict.items(), key=lambda item: item[1])

# Example usage for self-verification
example_dict = {"apple": 3, "banana": 1, "cherry": 2}
sorted_list = sort_dict_by_value(example_dict)
print(f"Original: {example_dict}")
print(f"Sorted: {sorted_list}")
```
        """,
        "Review agent": "CODE APPROVED. PROCEED TO DOCUMENTATION. The code is concise and uses the correct lambda function for key-based sorting.",
        "Document agent": """
# Documentation for `sort_dict_by_value`

## Overview
This function provides a straightforward way to sort a standard Python dictionary based on its associated values, returning the result as a list of sorted key-value tuples.

## Function Definition
```python
def sort_dict_by_value(data_dict: dict) -> list[tuple]:
```

| Parameter | Type | Description |
| :--- | :--- | :--- |
| `data_dict` | `dict` | The dictionary to be sorted. |

## Usage Examples
```python
data = {'z': 100, 'a': 5, 'c': 50}
result = sort_dict_by_value(data) 
# Expected output: [('a', 5), ('c', 50), ('z', 100)]
```
        """,
        "Test agent": """
```python
import unittest

class TestSorting(unittest.TestCase):

    def test_basic_sorting(self):
        data = {"apple": 3, "banana": 1, "cherry": 2}
        expected = [("banana", 1), ("cherry", 2), ("apple", 3)]
        self.assertEqual(sort_dict_by_value(data), expected)

    def test_empty_dict(self):
        self.assertEqual(sort_dict_by_value({}), [])

    def test_string_values(self):
        data = {"x": "b", "y": "c", "z": "a"}
        expected = [("z", "a"), ("x", "b"), ("y", "c")]
        self.assertEqual(sort_dict_by_value(data), expected)
```
        """,
        "Deployment agent": """
requirements.txt
```text
# This project is basic Python and requires no external dependencies.
# If testing, add:
# pytest
```

run.sh
```bash
#!/bin/bash
echo "Running the test suite..."
pytest test_sort_dict.py
echo "Deployment setup complete."
```
        """,
        "Streamlit agent": """
```python
import streamlit as st
from your_module import sort_dict_by_value # Assumed import

st.set_page_config(layout="centered", title="Dict Sorter")
st.title("Dictionary Value Sorter")

default_dict_str = '{"alpha": 10, "beta": 5, "gamma": 20}'
input_data = st.text_area("Enter your dictionary (JSON format):", value=default_dict_str, height=100)

if st.button("Sort"):
    try:
        # Safely evaluate input string into a dictionary
        data_dict = eval(input_data) 
        if not isinstance(data_dict, dict):
            st.error("Input must be a valid Python dictionary.")
        else:
            # sorted_result = sort_dict_by_value(data_dict) 
            st.subheader("Simulated Sorted Result")
            st.json(data_dict) # Displaying the input data for mock purposes
            st.caption("The function returns a list of (key, value) tuples.")
    except Exception as e:
        st.error(f"Error processing input: {e}")
```
        """,
    }
    time.sleep(2)
    return mock_results

if 'pipeline_results' not in st.session_state:
    st.session_state.pipeline_results = None

CODE_LANGUAGE_MAP = {
    "Coding agent": "python",
    "Test agent": "python",
    "Streamlit agent": "python",
}

st.set_page_config(layout="wide", page_title="Multi-Agent Development Tool")
st.title("🤖 Simple Agent Query Tool")
st.markdown("---")

# 1. User Input Prompt
user_query = st.text_area(
    "Enter your question:",
    value="Write a Python function to sort a dictionary by its values.",
    height=100
)
submit_button = st.button("🚀 Run Full Development Pipeline")

if submit_button:
    st.session_state.pipeline_results = None 
    
    with st.spinner(f"Running multi-agent pipeline for: '{user_query}'... (This may take time due to API calls)"):
        try:
            # Call the pipeline and store the dictionary result
            results = run_development_pipeline(user_query)
            st.session_state.pipeline_results = results

            st.success("Pipeline completed successfully! Select an agent to view the artifacts.")

        except Exception as e:
            st.error(f"Live pipeline failed ({type(e).__name__}: {e}). Falling back to mock results for UI testing.")

            mock_results = mock_pipeline(user_query)

            st.session_state.pipeline_results = mock_results

            st.success("Fallback successful. Select an agent to view the mock artifacts.")


st.markdown("---")
st.subheader("Agent Artifacts Viewer")

if st.session_state.pipeline_results is None:
    st.warning("The pipeline has not been run yet. Press the 'Run Full Development Pipeline' button above to start.")
else:
    AGENTS_KEYS = list(st.session_state.pipeline_results.keys())
    
    col_select, col_display = st.columns([1, 3])
    
    with col_select:
        agent_selection = st.selectbox(
            "Select the Agent's Final Output:",
            options=AGENTS_KEYS,
            index=AGENTS_KEYS.index("Coding agent") if "Coding agent" in AGENTS_KEYS else 0,
            key="agent_selector"
        )
    
    selected_output = st.session_state.pipeline_results.get(agent_selection, "Output not found for this agent.")

    with col_display:
        st.markdown(f"#### Final Artifact: **{agent_selection}**")

        if agent_selection in ["Requirement agent", "Review agent"]:
            st.info(selected_output)
            
        elif agent_selection == "Document agent":
            st.markdown(selected_output)
            
        else:
            language = CODE_LANGUAGE_MAP.get(agent_selection, "text") 
            st.code(selected_output.strip(), language=language)
