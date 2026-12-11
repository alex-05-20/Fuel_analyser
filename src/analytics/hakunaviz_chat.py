"""Conversational analysis using local tools and session-scoped result handles."""
import json
import urllib.error
import urllib.request
import uuid

import plotly.express as px

from src.analytics.hakunaviz_agent import schema, validate
from src.analytics.hakunaviz_data import build
from src.analytics.hakunaviz_tools import definitions, dispatch, evidence
from src.analytics.overview_charts import finish


def completion(messages, tools, key):
    body = dict(model='openai/gpt-oss-20b', messages=messages, tools=tools, temperature=0, max_completion_tokens=1200)
    req = urllib.request.Request('https://api.groq.com/openai/v1/chat/completions',
        data=json.dumps(body).encode(), headers={'Authorization':'Bearer '+key,'Content-Type':'application/json','User-Agent':'FuelAnalyser-Hakunaviz/1.0'})
    try:
        with urllib.request.urlopen(req, timeout=40) as response:
            return json.load(response)['choices'][0]['message']
    except urllib.error.HTTPError as err:
        raise ValueError({400:'Groq could not process the analysis request (HTTP 400).',413:'The analysis context exceeds the model limit. Start a new chart or narrow the period.',403:'Groq denied access (HTTP 403). Check model access.',401:'Check the Groq API key.',429:'Groq quota reached. Try again later.'}.get(err.code,f'Groq returned HTTP {err.code}. Try again later.')) from None
    except (OSError, KeyError, IndexError, TypeError):
        raise ValueError('Cannot reach the AI service or read its response.') from None


def chart(result, kind, x, y=None, color=None):
    functions = dict(histogram=px.histogram, box=px.box, scatter=px.scatter, line=px.line, bar=px.bar)
    if kind not in functions or x not in result.rows or any(c not in result.rows for c in (y,color) if c):
        raise ValueError('Select a supported chart and columns from the query result.')
    if kind != 'histogram' and not y:
        raise ValueError('Specify a y column.')
    options = dict(x=x,color=color)
    if y:
        options['y']=y
    if kind == 'bar':
        options['barmode']='group'
    return finish(functions[kind](result.rows, **options))


def answer(root, prompt, key, years, regions, history):
    tools = definitions()
    def tool(name, description, properties, required):
        return dict(type='function',function=dict(name=name,description=description,
            parameters=dict(type='object',properties=properties,required=required,additionalProperties=False)))
    string = {'type':'string'}
    tools.append(tool('plot','Plot columns from a previous local result.',{
        **{k:string for k in ['result','x','y','color','title']},
        'kind':{'type':'string','enum':['histogram','box','line','bar','scatter']}},['result','kind','x','title']))
    tools.append(dict(type='function',function=dict(name='dashboard_chart',description='Use for established dashboard measures, all-years trends, maps, heatmaps, availability, increases and latest department histogram.',parameters=schema(regions))))
    instruction = ('Answer in the question language using local tool evidence. Never invent numbers or causal explanations. '
        'Call tools for every data question. Use fields to discover columns. Use dashboard_chart for existing views, '
        'otherwise query, forecast and plot. Query only necessary fields. Plot each requested angle and trends/comparisons '
        'even without an explicit chart type. Do not ask to specify a chart already named. '
        'The department_histogram dashboard_chart shows current distributions for each department, all fuels by default. '
        'Historical dates require query instead. Use dashboard_chart for broad historical monthly series. '
        'Station record previews are samples; the UI displays the full result. Archives: '+str(years)+' Regions: '+str(regions))
    recent = [dict(role=m['role'], content=m['content'][:600]) for m in history[-4:]]
    messages=[dict(role='system',content=instruction),*recent,dict(role='user',content=prompt)]
    results={}
    outputs=[]
    for _ in range(10):
        msg=completion(messages,tools,key)
        calls=msg.get('tool_calls') or []
        if not calls:
            return dict(answer=msg.get('content') or 'No answer available.',outputs=outputs)
        messages.append(dict(role='assistant',content=msg.get('content'),tool_calls=calls))
        for call in calls:
            fn=call['function']
            try:
                args=json.loads(fn['arguments'])
                name=fn['name']
                if name=='plot':
                    result=results[args.pop('result')]
                    title=args.pop('title')
                    fig=chart(result,**args)
                    outputs.append(dict(fig=fig,table=result.rows,method=result.method,title=title,chart_id=uuid.uuid4().hex))
                    reply={'displayed':title}
                elif name=='dashboard_chart':
                    plan=validate(args,years,regions)
                    fig,table,method,title=build(root,plan)
                    outputs.append(dict(fig=fig,table=table,method=method,title=title,plan=plan,chart_id=uuid.uuid4().hex))
                    reply={'displayed':title,'method':method,'preview':json.loads(table.head(10).to_json(orient='records',date_format='iso'))}
                else:
                    result=dispatch(root,name,args)
                    if isinstance(result,dict):
                        reply=result
                    else:
                        ref='r'+str(len(results)+1)
                        results[ref]=result
                        outputs.append(dict(table=result.rows,method=result.method,title=name.capitalize()))
                        reply=dict(result=ref,columns=list(result.rows),method=result.method,**evidence(result,list(result.rows)))
            except (ValueError,KeyError,TypeError,OSError) as error:
                reply={'error':str(error)[:300]}
            # Send bounded evidence to the model. Keep full tables for display and export.
            content = json.dumps(reply, default=str, ensure_ascii=False)
            for field in ('rows', 'preview'):
                while len(content) > 1800 and reply.get(field) and isinstance(reply[field], list):
                    reply[field].pop()
                    content = json.dumps(reply, default=str, ensure_ascii=False)
            if len(content) > 1800:
                content = json.dumps({'summary': content[:1600], 'truncated': True})
            messages.append(dict(role='tool',tool_call_id=call['id'],content=content))
    return dict(answer='Reached the analysis limit. Available results are shown below.',outputs=outputs)

