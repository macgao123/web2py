'''
Created on Jun 13, 2014

@author: ainet
'''
from __future__ import print_function
import ldap

class LdapUser:
    def __init__(self,dn):
        self.displayName = dn
        self.host = 'nsn-intra.net'
        
    def getusrmail(self):
        conn = ldap.initialize('ldap://{0}'.format(self.host))
        try:
            conn.protocol_version = ldap.VERSION3
            conn.set_option(ldap.OPT_REFERRALS, 0)
            bind = conn.simple_bind_s('spadm.surepay@nokia.com','*IK<nhy6')
            base = 'dc=nsn-intra,dc=net'
            if len(self.displayName.split()) >= 2:
                criteria = '(&(objectClass=*)(displayName={0}))'.format(self.displayName)
            else:
                criteria = '(sAMAccountName={0})'.format(self.displayName)
            attr = ['mail']
            result = conn.search_s(base, ldap.SCOPE_SUBTREE, criteria, attr)
            try:
                log = result[0][1]
                email = log['mail'][0]
                return email
            except:
                print('{0}\'s info has somewrong')
        finally:
            conn.unbind()
