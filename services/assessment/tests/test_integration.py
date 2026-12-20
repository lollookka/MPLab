import os

import pytest

from services.assessment.execute_client import execute_code


@pytest.mark.integration
def test_real_controller_python_execution():
    if os.environ.get("MPLAB_RUN_INTEGRATION") != "1":
        pytest.skip("Set MPLAB_RUN_INTEGRATION=1 to run live MPLab integration")

    result = execute_code(
        "python",
        "print(int(input()) + 1)\n",
        "41\n",
    )
    assert result["status"] == "success"
    assert result["stdout"].strip() == "42"
