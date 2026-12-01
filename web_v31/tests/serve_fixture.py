"""Run explicitly for browser QA: uvicorn tests.serve_fixture:app. No database access."""
import os
import app as application
from tests.fixtures import payload
state={'count':int(os.getenv('TEST_VIEW_COUNT','9'))}
application.get_data=lambda:payload(state['count'])
app=application.app
@app.post('/__test/views/{count}')
def change(count:int):
    if count not in (0,4,9):return {'error':'fixture count'}
    state['count']=count
    return {'views':count}
