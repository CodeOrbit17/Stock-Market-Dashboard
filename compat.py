"""
compat.py
---------
Makes the same code work with older and newer Streamlit versions
(newer versions replaced use_container_width=True with width="stretch").
"""

import inspect


def stretch(func):
    """Keyword arguments that make a Streamlit element fill the available width."""
    try:
        param = inspect.signature(func).parameters.get("width")
    except (TypeError, ValueError):
        param = None
    if param is not None and isinstance(param.default, str):
        return {"width": "stretch"}
    return {"use_container_width": True}
