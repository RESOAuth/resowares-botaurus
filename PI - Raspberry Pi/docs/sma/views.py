"""Render each assembly separately using the same camera per row."""
from preview import main
def images():
    main('plan','0,0,0','.97',3)
    main('rear','0,0,0','.97',3)
    main('tab','0,0,0','6.6',2)
    main('tab-rear','0,0,0','6.6',2,'basic','-2.308,1.451,0')
    for kind in ('edge','up','flat'):
        print(kind,flush=True)
        panel=kind=='flat'
        main(kind+'-fitted-ants','-59,0,-43','.425' if panel else '.355',
             2 if kind=='edge' else 1.5,'high','0,0,3.7' if panel else '0,0,4.2')
        main(kind+'-jack','-44,0,49','.66' if panel else '.62',1.5,'high')
if __name__=='__main__':images()
