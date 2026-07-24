import traceback
from kode import main
try:
    main('test_out.xlsx', 'test_zip.zip', None, 'PERIODE PENAGIHAN FEBRUARI 2026 USAGE JANUARI 2026')
except Exception as e:
    traceback.print_exc()
