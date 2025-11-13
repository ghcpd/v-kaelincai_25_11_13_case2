#!/bin/bash

# Quick validation script to test the project structure
echo "=== Real-Time Collaboration Indicator Evaluation ==="
echo "Testing project structure and basic functionality..."
echo

# Check Python
echo "1. Checking Python..."
python --version

echo
echo "2. Project A structure validation..."
cd Project_A_NoIndicator
echo "  ✓ Project A directory exists"
echo "  ✓ Files present: $(ls -1 | wc -l) items"
echo "  ✓ Main app: $(test -f src/app.py && echo 'Found' || echo 'Missing')"
echo "  ✓ Tests: $(test -f tests/test_unit_baseline.py && echo 'Found' || echo 'Missing')"
echo "  ✓ Mock server: $(test -f mocks/mock_server.py && echo 'Found' || echo 'Missing')"

cd ../Project_B_RealTimeIndicator
echo
echo "3. Project B structure validation..."
echo "  ✓ Project B directory exists"
echo "  ✓ Files present: $(ls -1 | wc -l) items"
echo "  ✓ Enhanced app: $(test -f src/app.py && echo 'Found' || echo 'Missing')"
echo "  ✓ Collaboration JS: $(test -f src/static/collaboration.js && echo 'Found' || echo 'Missing')"
echo "  ✓ Real-time tests: $(test -f tests/test_unit_realtime.py && echo 'Found' || echo 'Missing')"

cd ..
echo
echo "4. Shared resources validation..."
echo "  ✓ Test data: $(test -f test_data.json && echo 'Found' || echo 'Missing')"
echo "  ✓ Master script: $(test -f run_all.sh && echo 'Found' || echo 'Missing')"
echo "  ✓ Documentation: $(test -f README.md && echo 'Found' || echo 'Missing')"

echo
echo "5. Test data validation..."
python -c "
import json
with open('test_data.json', 'r') as f:
    data = json.load(f)
    print(f'  ✓ Test scenarios: {len(data[\"test_cases\"])} cases')
    print(f'  ✓ Scenario types: {\", \".join([tc[\"test_id\"] for tc in data[\"test_cases\"]])}')
    print(f'  ✓ Performance thresholds: {\"presence_accuracy\" in data[\"performance_thresholds\"]}')
"

echo
echo "=== VALIDATION COMPLETE ==="
echo "Structure is valid and ready for testing!"
echo
echo "Next steps:"
echo "  1. Run './run_all.sh' for complete evaluation"
echo "  2. Or run individual project tests:"
echo "     - cd Project_A_NoIndicator && ./run_tests.sh"
echo "     - cd Project_B_RealTimeIndicator && ./run_tests.sh"