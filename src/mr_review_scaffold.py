# mr_review_scaffold.py
"""
MR Review Contest - Main Scaffold
CONTESTANTS: Complete the TODOs to make your MR review system work!

Your goal: Generate structured Dev and Business reviews for merge requests
Output format MUST be:
### Dev Review
[your dev review content]

### Business Review
[your business review content]
"""

import os
from typing import TypedDict, List
from langgraph.graph import StateGraph, END
from azure_openai_helper import AzureOpenAIHelper

# Initialize Azure OpenAI
llm_helper = AzureOpenAIHelper()

# =========================
# --- STATE DEFINITION ---
# =========================
class AgentState(TypedDict):
    """State that flows through the LangGraph workflow"""
    diff_content: str
    story: str
    dev_review: str
    business_review: str
    messages: List[str]

# =========================
# --- PROMPT TEMPLATES ---
# =========================
# TODO 1: Customize these prompts to generate high-quality reviews
DEV_PROMPT_TEMPLATE = """
You are a senior software developer reviewing a code change.

TODO: Add specific instructions for what to look for:
- Code quality issues
- Potential bugs
- Performance concerns
- Best practices violations
- Security issues

Format your response as a structured developer review.
"""

BUSINESS_PROMPT_TEMPLATE = """
You are a product manager reviewing a code change against business requirements.

TODO: Add specific instructions for business review:
- Does the code implement the story requirements?
- Are there any missing features?
- Does it align with user expectations?
- Are there edge cases not covered?

Format your response as a structured business review.
"""

# =========================
# --- DIFF PARSER ---
# =========================
def parse_diff(diff_content: str) -> dict:
    """
    Parse git diff to extract meaningful information
    
    TODO 2: Enhance this parser to extract:
    - File names changed
    - Functions modified
    - Lines added/removed per file
    - Change patterns (refactoring, new features, bug fixes)
    """
    lines = diff_content.splitlines()
    
    # Basic parsing (contestants should improve this)
    added = [l[1:] for l in lines if l.startswith("+") and not l.startswith("+++")]
    removed = [l[1:] for l in lines if l.startswith("-") and not l.startswith("---")]
    
    summary = {
        "added_lines": len(added),
        "removed_lines": len(removed),
        "total_changes": len(added) + len(removed),
        "added_content": added[:5],  # First 5 additions
        "removed_content": removed[:5]  # First 5 removals
    }
    
    return summary

# =========================
# --- LANGGRAPH NODES ---
# =========================
def dev_review_node(state: AgentState) -> AgentState:
    """
    Node 1: Generate developer review
    
    TODO 3: Improve this node to:
    - Build a comprehensive prompt using DEV_PROMPT_TEMPLATE
    - Include parsed diff details
    - Reference the user story
    - Call Azure OpenAI effectively
    """
    parsed_diff = parse_diff(state["diff_content"])
    
    # Build prompt (contestants should enhance this)
    prompt = f"""{DEV_PROMPT_TEMPLATE}
    
User Story:
{state['story']}

Code Changes Summary:
- Lines added: {parsed_diff['added_lines']}
- Lines removed: {parsed_diff['removed_lines']}

Diff Content:
{state['diff_content'][:500]}...

Provide a thorough developer review:"""
    
    # Call Azure OpenAI
    response = llm_helper.call_llm(prompt, max_tokens=800)
    
    return {
        "diff_content": state["diff_content"],
        "story": state["story"],
        "dev_review": f"### Dev Review\\n{response}\\n",
        "business_review": state.get("business_review", ""),
        "messages": state["messages"] + ["dev_review_done"]
    }

def business_review_node(state: AgentState) -> AgentState:
    """
    Node 2: Generate business/product review
    
    TODO 4: Improve this node to:
    - Focus on business requirements alignment
    - Check if story acceptance criteria are met
    - Identify gaps between story and implementation
    """
    parsed_diff = parse_diff(state["diff_content"])
    
    # Build prompt
    prompt = f"""{BUSINESS_PROMPT_TEMPLATE}
    
User Story:
{state['story']}

Code Changes Summary:
- Lines added: {parsed_diff['added_lines']}
- Lines removed: {parsed_diff['removed_lines']}

Developer Review (for context):
{state['dev_review']}

Diff Content:
{state['diff_content'][:500]}...

Provide a thorough business review:"""
    
    # Call Azure OpenAI
    response = llm_helper.call_llm(prompt, max_tokens=800)
    
    return {
        "diff_content": state["diff_content"],
        "story": state["story"],
        "dev_review": state["dev_review"],
        "business_review": f"### Business Review\\n{response}\\n",
        "messages": state["messages"] + ["business_review_done"]
    }

def join_node(state: AgentState) -> AgentState:
    """
    Node 3: Combine reviews and output final result
    
    TODO 5 (OPTIONAL): Add post-processing like:
    - Summary generation
    - Priority ranking of issues found
    - Actionable recommendations
    """
    full_output = state["dev_review"] + state["business_review"]
    
    print("\\n" + "="*70)
    print("FINAL MR REVIEW OUTPUT")
    print("="*70)
    print(full_output)
    print("="*70 + "\\n")
    
    return {
        **state,
        "messages": state["messages"] + ["review_complete"]
    }

# =========================
# --- GRAPH CONSTRUCTION ---
# =========================
def build_workflow() -> StateGraph:
    """
    Build the LangGraph workflow
    
    TODO 6 (ADVANCED): Customize the workflow:
    - Add parallel execution of dev/business reviews
    - Add conditional routing based on diff size
    - Add iterative refinement loops
    """
    workflow = StateGraph(state_schema=AgentState)
    
    # Add nodes
    workflow.add_node("dev_review", dev_review_node)
    workflow.add_node("business_review", business_review_node)
    workflow.add_node("join", join_node)
    
    # Define edges (sequential flow)
    workflow.add_edge("dev_review", "business_review")
    workflow.add_edge("business_review", "join")
    workflow.add_edge("join", END)
    
    # Set entry point
    workflow.set_entry_point("dev_review")
    
    return workflow.compile()

# =========================
# --- FILE LOADING ---
# =========================
def load_mr_files(diff_file: str, story_file: str) -> AgentState:
    """Load MR diff and story from files"""
    with open(diff_file, "r", encoding="utf-8") as df:
        diff = df.read()
    with open(story_file, "r", encoding="utf-8") as sf:
        story = sf.read()
    
    return {
        "diff_content": diff,
        "story": story,
        "dev_review": "",
        "business_review": "",
        "messages": []
    }

# =========================
# --- MAIN EXECUTION ---
# =========================
if __name__ == "__main__":
    import sys
    
    # Usage: python mr_review_scaffold.py <diff_file> <story_file>
    if len(sys.argv) < 3:
        print("Usage: python mr_review_scaffold.py <diff_file> <story_file>")
        print("Example: python mr_review_scaffold.py data/tier1/mr_001_diff.diff data/tier1/mr_001_story.txt")
        sys.exit(1)
    
    diff_path = sys.argv
    story_path = sys.argv
    
    # Load MR files
    initial_state = load_mr_files(diff_path, story_path)
    
    # Build and run workflow
    app = build_workflow()
    result = app.invoke(initial_state)
    
    print("\\n✅ Review completed successfully!")
