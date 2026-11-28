"""Local functions exposed to the conversational assistant."""
import json

from src.analytics.hakunaviz_catalog import FieldCatalog
from src.analytics.hakunaviz_query import query
from src.analytics.hakunaviz_forecast import forecast_fuels

STRING = {'type':'string'}
STRINGS = {'type':'array','items':STRING}
YEAR = {'type':'integer','minimum':1000,'maximum':9999}
SOURCE = {'type':'string','enum':['current','historical']}
OPERATIONS = {
    'fields': ('List physical fields for a snapshot or one archive year.', {'source':SOURCE,'year':YEAR}, ['source']),
    'forecast': ('National price forecast for the selected fuels.', {'fuels':STRINGS}, ['fuels']),
    'query': ('Query local records or aggregate values. Historical derived fields: day, month, year, department, region (region code). Current snapshot uses original French column names. For records specify fields. Group mean_price by fuel for separate prices.', {
        'source':SOURCE,'years':{'type':'array','items':YEAR},
        'measure':{'type':'string','enum':['records','mean_price','count','station_count']},
        'fields':STRINGS,'group_by':STRINGS,'filters':{'type':'object','additionalProperties':STRINGS},
        'start':STRING,'end':STRING,'sort':STRING,'descending':{'type':'boolean'}}, ['source','measure'])}


def definitions():
    return [{'type':'function','function':{'name':name,'description':description,
             'parameters':{'type':'object','properties':properties,'required':required,'additionalProperties':False}}}
            for name,(description,properties,required) in OPERATIONS.items()]


def check(value, rule):
    kind = rule['type']
    cls = {'string':str,'integer':int,'boolean':bool,'array':list,'object':dict}[kind]
    if type(value) is not cls or ('enum' in rule and value not in rule['enum']):
        raise ValueError('Invalid tool argument.')
    if kind == 'integer' and not 1000 <= value <= 9999:
        raise ValueError('Invalid archive year.')
    if kind == 'array':
        for item in value:
            check(item,rule['items'])
    if kind == 'object':
        for item in value.values():
            check(item,rule['additionalProperties'])


def dispatch(root, name, args):
    if name not in OPERATIONS or not isinstance(args,dict):
        raise ValueError('Unknown tool or arguments.')
    _, properties, required = OPERATIONS[name]
    if set(args)-properties.keys() or not set(required)<=args.keys():
        raise ValueError('Unexpected or missing tool arguments.')
    for key,value in args.items():
        check(value,properties[key])
    if name == 'fields':
        return FieldCatalog(root).fields(**args)
    if name == 'forecast':
        return forecast_fuels(root,**args)
    return query(root,**args)


def evidence(result, columns, row_limit=12):
    """Explicit projection for narration, separate from the full local table."""
    if not set(columns)<=set(result.rows):
        raise ValueError('Evidence field unavailable.')
    return {'total_rows':len(result.rows),'rows':json.loads(result.rows.loc[:,columns].head(row_limit)
            .to_json(orient='records',date_format='iso'))}

