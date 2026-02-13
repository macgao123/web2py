# -*- coding: utf-8 -*-
__author__ = 'yanzhizh'

import ssl
import httplib
import hashlib
import sys
import json
from gluon.tools import Auth
from gluon.tools import callback
from gluon.tools import DEFAULT
from gluon import *

from gluon.dal.objects import Row


class IAMAuth(Auth):
    """
    Login will be done via IAM, instead of web2py's login form.
    """

    def __init__(self, environment=None, db=None, mailer=True,
                 hmac_key=None, controller='default', function='user',
                 cas_provider=None, signature=True, secure=False,
                 csrf_prevention=True, propagate_extension=None):

        super(IAMAuth, self).__init__(environment=environment, db=db, mailer=mailer,
                 hmac_key=hmac_key, controller=controller, function=function,
                 cas_provider=cas_provider, signature=signature, secure=secure,
                 csrf_prevention=csrf_prevention, propagate_extension=propagate_extension)

    def login(
        self,
        next=DEFAULT,
        onvalidation=DEFAULT,
        onaccept=DEFAULT,
        log=DEFAULT,
    ):

        request = current.request
        if not request.args:
            request.args = dict(prm='')
        table_user = self.table_user()
        settings = self.settings
        if 'username' in table_user.fields or \
                not settings.login_email_validate:
            tmpvalidator = IS_NOT_EMPTY(error_message=self.messages.is_empty)
            if not settings.username_case_sensitive:
                tmpvalidator = [IS_LOWER(), tmpvalidator]
        else:
            tmpvalidator = IS_EMAIL(error_message=self.messages.invalid_email)
            if not settings.email_case_sensitive:
                tmpvalidator = [IS_LOWER(), tmpvalidator]

        request = current.request
        response = current.response
        session = current.session

        passfield = settings.password_field
        try:
            table_user[passfield].requires[-1].min_length = 0
        except:
            pass

        ### use session for federated login
        snext = self.get_vars_next()
        if snext and self.settings.prevent_open_redirect_attacks:
            items = snext.split('/')
            if '//' in snext and items[2] != request.env.http_host:
                snext = None

        if snext:
            session._auth_next = snext
        elif session._auth_next:
            snext = session._auth_next
        ### pass

        if next is DEFAULT:
            # important for security
            next = settings.login_next
            user_next = snext
            if user_next:
                external = user_next.split('://')
                if external[0].lower() in ['http', 'https', 'ftp']:
                    host_next = user_next.split('//', 1)[-1].split('/')[0]
                    if host_next in settings.cas_domains:
                        next = user_next
                else:
                    next = user_next
        if onvalidation is DEFAULT:
            onvalidation = settings.login_onvalidation
        if onaccept is DEFAULT:
            onaccept = settings.login_onaccept
        if log is DEFAULT:
            log = self.messages['login_log']

        onfail = settings.login_onfail

        user = None  # default

        if settings.remember_me_form:
            extra_fields = [
                Field('remember_me','boolean',default=False,
                      label = self.messages.label_remember_me)]
        else:
            extra_fields = []

        # do we use our own login form, or from a central source?
        if settings.login_form == self:
            if 'ARPT' not in request.vars and 'aas_k' not in request.vars:
                aas_r = URL(a=request.application, c=request.controller, f=request.function, args=request.args,
                            vars=request.vars, scheme=True, host=True)
                auth_service = 'https://ima.app.alcatel-lucent.com/rpc/authenticate_webapp.jsp'
                auth_url = auth_service + '?aas_w=2&aas_i=SPADM&aas_r={0}\&SMSESSION=NO'.format(aas_r)
                redirect(auth_url, client_side=settings.client_side)

            #get username from authorization server
            #workaround of ssl issue "EOF occurred in violation of protocol" on windows platform
            if sys.platform in ['win32', 'linux2']:
                from functools import wraps
                def sslwrap(func):
                    @wraps(func)
                    def bar(*args, **kw):
                        kw['ssl_version'] = ssl.PROTOCOL_TLSv1
                        return func(*args, **kw)
                    return bar
                ssl.wrap_socket = sslwrap(ssl.wrap_socket)
            iam = httplib.HTTPSConnection('ima.app.alcatel-lucent.com')
            hds = {'Cookie':'ARPT={0}'.format(request.vars['ARPT'])}
            aas_k = hashlib.md5('SPADM'+request.vars['aas_k']).hexdigest()
            url = '/rpc/authenticate_webapp.jsp?aas_k={0}'.format(aas_k)
            iam.request('GET', url, headers=hds)
            res = iam.getresponse()
            csl = res.read()
            iam.close()

            ad4_user = self.query_user(csl)
            if ad4_user:
                registration_id = URL(a=request.application, c=request.controller, f=request.function,
                                      args=['cas', csl],scheme=True, host=True)
                user = self.get_or_create_user(table_user._filter_fields(dict(username=csl,
                                                                              registration_id=registration_id)),
                                               settings.update_fields)

            if not user:
                self.log_event(self.messages['login_failed_log'],
                               request.post_vars)
                # invalid login
                session.flash = self.messages.invalid_login
                callback(onfail, None)
                redirect(
                    self.url(args=request.args, vars=request.get_vars),
                    client_side=settings.client_side)
        else:  # use a central authentication server
            cas = settings.login_form
            cas_user = cas.get_user()
            if cas_user:
                cas_user[passfield] = None
                user = self.get_or_create_user(
                    table_user._filter_fields(cas_user),
                    settings.update_fields)
            elif hasattr(cas, 'login_form'):
                return cas.login_form()
            else:
                # we need to pass through login again before going on
                next = self.url(settings.function, args='login')
                redirect(cas.login_url(next),
                         client_side=settings.client_side)


        # process authenticated users
        if user:
            for field1, field2 in [['first_name', 'firstname'], ['last_name', 'lastname'], ['email', 'mail']]:
                if user[field1] != ad4_user[field2]:
                    user[field1] = ad4_user[field2]
                    user.update_record()
            for key in ad4_user:
                if key in user and user[key] != ad4_user[key]:
                    user[key] = ad4_user[key]
                    user.update_record()
            #user.update(ad4_user)
            # process authenticated users
            # user wants to be logged in for longer
            self.login_user(user)
            session.auth.expiration = \
                request.post_vars.remember_me and \
                settings.long_expiration or \
                settings.expiration
            session.auth.remember_me = 'remember_me' in request.post_vars
            self.log_event(log, user)
            session.flash = self.messages.logged_in

        # how to continue
        if settings.login_form == self:
            if user:
                callback(onaccept, None)
                if next == session._auth_next:
                    session._auth_next = None
                redirect(next, client_side=settings.client_side)
            callback(onfail, None)
            redirect(self.url(args=request.args, vars=request.get_vars),client_side=settings.client_side)
        elif user:
            callback(onaccept, None)

        if snext == session._auth_next:
            del session._auth_next
        redirect(snext, client_side=settings.client_side)

    def query_user(self, csl):
        if not csl:
            return {}
        dquery =  httplib.HTTPConnection('dquery.app.alcatel-lucent.com')
        url = '/ws/rest/json/search/{0}'.format(csl)
        dquery.request('GET', url)
        res = dquery.getresponse()
        try:
            ad4_user = json.loads(res.read())
        except ValueError,e:
            ad4_user = {}
        res.close()
        return ad4_user
