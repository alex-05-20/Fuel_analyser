"""Display labels only: never alter stored source categories."""
def road_label(value):
    return {'Tous les types':'All road types','Tous':'All road types','Route':'Road','Autoroute':'Motorway'}.get(value,value)
