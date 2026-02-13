# -*- coding: utf-8 -*-
db.define_table('labinfo',
                Field('hostname'),
                Field('hostip'),
                Field('envip1'),
                Field('envip2'),
                Field('envip3'),
                Field('envip4'),
                Field('envip5'),
                Field('envip6'),
                Field('envip7'),
                Field('envip8'),
                Field('envip9'),
                Field('gateway'),
                migrate=False
                #migrate='labinfo.table'
               )

db.define_table('kvmlabusage',
                Field('labname', 'string'),
                Field('labuser', 'string'),
                Field('datefrom', 'date'),
                Field('dateto', 'date'),
                Field('extno', 'string'),
                Field('ptversion', 'string'),
                Field('dbtype', 'string'),
                Field('ndbversion', 'string'),
                Field('spa', 'string'),
                Field('release', 'string'),
                Field('testtype', 'string'),
                Field('customerdata', 'string'),
                Field('featureid', 'string'),
                Field('manager', 'string'),
                Field('labtype', 'string'),
                Field('free', 'string',default='yes',required=(['yes','no'])),
                Field('ss7', 'string',default='ITU',required=(['ITU','ANSI'])),
                Field('email', 'string'),
                Field('ha','string'),
                Field('mate', 'string'),
                Field('comment', 'string'),
                migrate=False
                #migrate='kvmlabusage.table'
                )

db.define_table('trticket',
                Field('title', 'string'),
                Field('tickettype', 'string'),
                Field('labuser', 'string'),
                Field('email', 'string'),
                Field('ticketcmt', 'list:string'),
                Field('status', 'string'),
                Field('credate', 'datetime'),
                Field('clsdate', 'datetime'),
                Field('spenttime', 'string'),
                Field('tktor', 'string'),
                Field('valid', 'string', default='clean'),
                Field('ticketargs', 'string'),
                migrate=False
                #migrate='trticket.table'
                )

db.define_table('spainstall',
                Field('labname', 'string'),
                Field('release', 'string'),
                Field('dbtype', 'string'),
                Field('spas', 'list:string'),
                Field('dbs', 'list:string'),
                Field('trid', 'string'),
                Field('dftn', 'string', default='DFT'),
                migrate=False
                #migrate='spainstall.table'
                )

db.define_table('restart',
                Field('labname', 'string'),
                Field('trticketid', 'string'),
                migrate=False
                #migrate='restart.table'
                )

db.define_table('mcasinstall',
                Field('labname', 'string'),
                Field('trticketid', 'string'),
                migrate=False
                #migrate='mcasinstall.table'
                )

db.define_table('kvmticket',
                Field('ss7', 'string'),
                Field('labuser', 'string'),
                Field('datefrom', 'date'),
                Field('dateto', 'date'),
                Field('extno', 'string'),
                Field('ptversion', 'string'),
                Field('spa', 'string'),
                Field('release', 'string'),
                Field('testtype', 'string'),
                Field('customerdata', 'string'),
                Field('featureid', 'string'),
                Field('manager', 'string'),
                Field('labtype', 'string'),
                Field('status', 'string'),
                Field('dbtype', 'string'),
                Field('ndbversion', 'string'),
                Field('credate', 'datetime'),
                Field('clsdate', 'datetime'),
                Field('spenttime', 'string'),
                Field('tktor', 'string'),
                Field('email', 'string'),
                Field('mate', 'string'),
                Field('ha', 'string'),
                Field('number', 'string'),
                Field('matewith', 'string'),
                Field('hawith', 'string'),
                Field('valid', 'string', default='clean'),
                migrate=False
                #migrate='kvmticket.table'
                )
#
#db.define_table('releaseptmap',
#               Field('mcas', 'string'),
#               Field('esm', 'string'),
#               Field('release', 'string'),
#               migrate=False
#               #migrate='releaseptmap.table'
#)
#
db.define_table('ticketowner',
                Field('tickettype', requires=IS_IN_SET(['kvm atca','kvm esm','atca mate', 'real lab', 'mcas upgrade','spa & rtdb install','sanity check','esm ha','kvm lab support','eprs support','mgts support','real lab support'])),
                Field('owner', 'string'),
                Field('email', 'string'),
                migrate=False
                #migrate='ticketowner.table'
                )

db.define_table('labuser',
                Field('name', 'string'),
                Field('csl', 'string'),
                Field('email', 'string'),
                Field('phone', 'string'),
                Field('manager', 'string'),
                Field('valid', 'string', default='yes',required=(['yes','no'])),
                migrate=False
                #migrate='labuser.table'
                )
                
db.define_table('managerinfo',
                Field('manager', 'string'),
                Field('email', 'string'),
                Field('phone', 'string'),
                migrate=False
                #migrate='managerinfo.table'
                )

db.define_table('reallab',
                Field('data', 'json'),
                migrate=False  
                # migrate='reallab.table'
                )

db.define_table('emailtosendusr',
                Field('kvmticketid', 'integer'),
                Field('labname', 'list:string'),
                migrate=False
                )

response.left_sidemenu = [
    (T('Lab Request'), False, URL(f='kvmatca'), [], [URL(f='kvmesm')]),
    (T('Lab Support'), False, URL(f='labsupport'), [], []),
    (T('Lab Info'), False, URL(f='labinfo'), [], []),
    (T('View'), False, URL(f='view'), [], []),
    (T('Report'), False, URL(f='report'), [], []),
    (T('Admin'), False, URL(f='ticketadmin'), [], [URL(f='kvmlabadmin'), URL(f='ptreleasemap'), URL(f='ticketowner'), URL(f='managerinfo')])
]

import logging
logger = logging.getLogger("web2py.app.spadm")
logger.setLevel(logging.DEBUG)
#
#log messages of various importance
#logger.debug("Just checking that %s" % details)
#logger.info("You ought to know that %s" % details)
#logger.warn("Mind that %s" % details)
#logger.error("Oops, something bad happened %s" % details)
#