"""Translate requests to a small, validated chart language; never execute model code."""
import json
import re
import urllib.request
import urllib.error

FUELS = ['Gazole', 'SP95', 'SP98', 'E10', 'E85', 'GPLc']
KINDS = ['line', 'bar', 'heatmap', 'map', 'availability', 'increases', 'department_histogram', 'clarification']
NETWORKS = {'all': 'Tous les types', 'road': 'Route', 'motorway': 'Autoroute'}


def schema(regions):
    properties = {
        'kind': {'type': 'string', 'enum': KINDS},
        'fuels': {'type': 'array', 'items': {'type': 'string', 'enum': FUELS}},
        'start': {'type': ['string', 'null']},
        'end': {'type': ['string', 'null']},
        'region': {'type': 'string', 'enum': list(regions)},
        'network': {'type': 'string', 'enum': list(NETWORKS)},
        'metric': {'type': 'string', 'enum': ['price', 'tank50']},
        'clarification': {'type': 'string'},
    }
    return {'type': 'object', 'properties': properties, 'required': list(properties), 'additionalProperties': False}


def validate(plan, years, regions):
    if not isinstance(plan, dict) or set(plan) != set(schema(regions)['properties']):
        raise ValueError('The assistant returned an unsupported request. Please rephrase.')
    for field, options in [('kind', KINDS), ('network', NETWORKS), ('region', regions), ('metric', ['price', 'tank50'])]:
        if not isinstance(plan[field], str) or plan[field] not in options:
            raise ValueError('An unsupported chart or filter was rejected.')
    if not isinstance(plan['clarification'], str) or len(plan['clarification']) > 800:
        raise ValueError('The clarification is invalid.')
    fuels = plan['fuels']
    if not isinstance(fuels, list) or not 1 <= len(fuels) <= 6 or any(not isinstance(f, str) or f not in FUELS for f in fuels) or len(set(fuels)) != len(fuels):
        raise ValueError('Choose one or more of the six available fuels.')
    for field in ['start', 'end']:
        value = plan[field]
        if value is not None and (not isinstance(value, str) or not re.fullmatch(r'[0-9]{4}-(0[1-9]|1[0-2])', value) or int(value[:4]) not in years):
            raise ValueError('The requested period is outside the local archives. Use available years.')
    if plan['start'] and plan['end'] and plan['start'] > plan['end']:
        raise ValueError('The start month must precede the end month.')
    if plan['kind'] == 'heatmap' and len(fuels) != 1:
        raise ValueError('Please choose one fuel for the year-by-month heatmap.')
    if plan['kind'] == 'map' and plan['region'] != 'France':
        raise ValueError('The regional comparison map requires France as the area.')
    if plan['kind'] in ['map', 'availability', 'increases'] and plan['metric'] != 'price':
        raise ValueError('This chart does not support the 50 L measure.')
    if plan['kind'] == 'department_histogram' and (plan['start'] or plan['end'] or plan['metric'] != 'price'):
        raise ValueError('Department price histograms use the latest snapshot in €/L.')
    if plan['kind'] == 'availability' and (plan['start'] or plan['end']):
        raise ValueError('Availability is available only for the latest local snapshot, not historical dates.')
    return dict(plan)


def request_plan(prompt, key, years, regions):
    if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > 2000:
        raise ValueError('Write a request between 1 and 2,000 characters.')
    instructions = (
        'You plan charts for Fuel Analyser. Return only the required JSON. Never generate code, facts, prices or causal explanations. '
        'Interpret French or English. UI explanations in English. Each request is independent. '
        'For a price histogram by department use department_histogram, with null dates for latest snapshot. If historical dates were requested, explain this limitation. '
        'Supported: line=monthly price evolution; bar=period mean per fuel; heatmap=years x months for ONE fuel; '
        'map=mainland French regions and Corsica, percentage gap to national mean; availability=current available stations per fuel; '
        'increases=top 10 positive month-over-month increases, complete consecutive months only. '
        'metric price is EUR/L; tank50 multiplies prices by 50 (only line/bar/heatmap). '
        'Dates start/end are YYYY-MM inclusive or null for all local history. Do not silently discard a requested filter or measure. '
        'Availability has no history: both dates null. Default all six fuels, all road types, France, all years. '
        'Road means all non-motorway roads, not only national roads. Map region must be France. '
        'For unsupported requests (inflation, causes, forecasts, station addresses, unavailable years, daily/weekly data, '
        'unavailability, unsupported chart types), or ambiguous heatmap fuel, use kind clarification with a short question, '
        'dates null, valid default filters. Never claim a dataset contains unavailable variables. '
        'Otherwise clarification is empty. Available years: ' + json.dumps(years) + '. Regions: ' + json.dumps(regions, ensure_ascii=False)
    )
    body = {'model': 'openai/gpt-oss-20b', 'messages': [{'role': 'system', 'content': instructions}, {'role': 'user', 'content': prompt}],
            'max_completion_tokens': 1600, 'temperature': 0,
            'response_format': {'type': 'json_schema', 'json_schema': {'name': 'fuel_chart', 'strict': True, 'schema': schema(regions)}}}
    request = urllib.request.Request('https://api.groq.com/openai/v1/chat/completions', data=json.dumps(body).encode('utf-8'),
        headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json', 'User-Agent': 'FuelAnalyser-Hakunaviz/1.0'}, method='POST')
    try:
        with urllib.request.urlopen(request, timeout=40) as response:
            payload = json.load(response)
    except urllib.error.HTTPError as exc:
        message = {401: 'The Groq key is invalid. Check the local configuration.', 403: 'Groq refused access. Check model permissions.',
                   429: 'The shared Groq quota is reached. Please try again later.'}.get(exc.code, 'The AI service is temporarily unavailable. Please try again later.')
        raise ValueError(message) from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise ValueError('Cannot reach the AI service. Check the Internet connection; other pages still work offline.') from None
    try:
        choice = payload['choices'][0]
        if choice.get('finish_reason') != 'stop':
            raise ValueError()
        plan = json.loads(choice['message']['content'])
    except (KeyError, IndexError, TypeError, ValueError):
        raise ValueError('The assistant did not return a complete chart request. Please rephrase.') from None
    return validate(plan, years, regions)
