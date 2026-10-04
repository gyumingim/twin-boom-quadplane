import adsk.core, adsk.fusion, traceback
def run(_context: str):
    try:
        app = adsk.core.Application.get()
        des = adsk.fusion.Design.cast(app.activeProduct)
        print('doc', app.activeDocument.name, 'type', des.designType, 'units', des.unitsManager.defaultLengthUnits, 'fus', des.fusionUnitsManager.distanceDisplayUnits)
        root = des.rootComponent
        print('root', root.name, 'bodies', root.bRepBodies.count, 'sketches', root.sketches.count, 'planes', root.constructionPlanes.count, 'axes', root.constructionAxes.count, 'occ', root.occurrences.count)
        for b in root.bRepBodies: print(' body', b.name, b.isSolid, b.boundingBox.minPoint.asArray(), b.boundingBox.maxPoint.asArray())
        for s in root.sketches: print(' sketch', s.name, s.referencePlane.name if hasattr(s.referencePlane,'name') else '')
        for p in root.constructionPlanes: print(' plane', p.name)
        for o in root.occurrences: print(' occ', o.name, o.component.bRepBodies.count)
        tl = des.timeline
        print('timeline', tl.count)
        for i in range(tl.count):
            it = tl.item(i)
            print('  tl', i, it.name, type(it.entity).__name__ if it.entity else None)
        print('params', des.userParameters.count)
        for p in des.userParameters: print('  up', p.name, p.expression)
    except:
        print(traceback.format_exc())
