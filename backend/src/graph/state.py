import operator
from typing import Any, Dict, List, Optional,Annotated,TypedDict

# define the schema for the compliance results
# Error report structure
class ComplianceIssue(TypedDict):
    category: str
    description: str # specific details of violation
    severity: str # Critical ! warning
    timestamp: Optional[str]


# define the global graph state
# This defines the state that gets passed around in the agentic workflow
class VideoAuditState(TypedDict):
    ''' define the data schema for langgraph execution content 
    main container : holds all the information about the audit right from the
    initial video url to the final report and compliance results. This state gets updated at each step of the workflow and is passed around to all the agents
    '''
    # input parameters
    video_url: str
    video_id: str
    azure_video_id: Optional[str]  # set after upload; reused if present

    # ingestion and extraction data
    local_file_path: Optional[str]
    video_metadata: Dict[str, Any]  # {"duration": 120, "resolution": "1920x1080", ...}
    transcript: Optional[str] # Fully extracted transcript text from the video
    ocr_text: List[str] 

    # analysis output
    # stores the list of all the violations found by AI
    compliance_results: Annotated[List[ComplianceIssue], operator.add]

    # final deleverables
    final_status : str  # PASS/FAIL
    final_report: str # markdown format

    # system oberservability
    # errors : API timeout,system level errors
    errors: Annotated[List[str], operator.add]

