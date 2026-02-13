# -*- coding: utf-8 -*-
# this file is released under public domain and you can use without limitations
__author__ = 'yanzhizh'

import time
import datetime
import csv
import StringIO
from searchcrs import query_ccms


def index():
    response.view = 'qa/index.html'
    return dict()


def report():
    response.view = 'qa/index.html'
    return dict()


def search_crs():
    phase_list = ['Feature_Test', 'System_Test']
    fmt = '%Y-%m-%d'
    try:
        start_date = datetime.datetime.strptime(request.vars.start_date, fmt).date()
    except Exception, e:
        start_date = datetime.date.today()
        request.vars.start_date = start_date.strftime(fmt)
    try:
        end_date = datetime.datetime.strptime(request.vars.end_date, fmt).date()
        request.vars.end_date = end_date.strftime(fmt)
    except Exception, e:
        end_date = datetime.date.today()
    phase_found = request.vars.phase_found if request.vars.phase_found in phase_list else phase_list[0]

    # delete form data from url
    refresh = request.vars.pop('refresh', False) == 'true'
    export = request.vars.pop('export', False) == 'xls'
    try:
        sort = request.vars.pop('sort', False)
        sort_direction = 'descend' if sort.startswith('alt-') else 'ascend'
        sort_field = sort_field = sort[4:] if sort.startswith('alt-') else sort
    except AttributeError, e:
        sort_direction = None
        sort_field = None

    form = SQLFORM.factory(Field('start_date', 'string', label='From', default=start_date),
                           Field('end_date', 'string', label='To', default=end_date),
                           Field('phase_found', 'string', label='Phase', default=phase_found,
                                 requires=IS_IN_SET(phase_list)),
                           formstyle='bootstrap3_inline', _id='cr_search_form')
    form['_class'] = 'form-inline'
    for span in form.elements('.help-block'):
        span['_class'] += ' sr-only'
    btn_group = form.element(_type='submit').parent
    btn_group['_class'] = 'col-sm-12'
    btn_group.element('input', replace=A('submit', _class='btn btn-primary form-control submit'))

    if form.process().accepted or refresh or export or sort:
        if start_date > end_date:  # start date is after end date
            form.errors['start_date'] = 'start date should not after end date'
            form.errors['end_date'] = 'end date should not before start date'
            response.flash = ''
            return dict(form=form)

        crs_key = '{0}-{1}-{2}'.format(phase_found, start_date.strftime(fmt), end_date.strftime(fmt))
        query = (db.search_cr_cache.crs_key == crs_key)
        crs_record = db(query).select().first()
        cache_expired = False
        if crs_record:
            crs = crs_record.cached_crs
            try:
                cache_expired = int(time.time()) - crs_record.cached_timestamp > 3600
            except Exception, e:
                cache_expired = True
        if not crs_record or cache_expired or refresh:
            success, crs = query_ccms(request.vars)
            if not success:  # can't get cr information from ccms and ecms server
                response.flash = crs
                return dict(form=form)
            new_data = dict(crs_key=crs_key, cached_crs=crs, cached_timestamp=int(time.time()))
            db.search_cr_cache.update_or_insert(query, **new_data)

        cols = ['cr_number', 'severity', 'featid', 'tester', 'creator_full', 'owner_full', 'tmgr_full',
                'phase_found', 'state', 'abstract', 'run', 'cr_type', 'category', 'product', 'priority',
                'create_date', 'sub_system', 'cust_doc_change', 'planned_date', 'found_in_pcs',
                'site_mastered', 'creator', 'owner_dept', 'hw_pcn_required', 'owner', 'tmgr']

        if export:  # export table to an Excel file
            export_table = StringIO.StringIO()
            export_writer = csv.DictWriter(export_table, fieldnames=cols)
            export_writer.writeheader()
            for cr in crs:
                export_writer.writerow(cr)
            export_table.seek(0)
            response.headers['Content-Type'] = 'text/csv'
            response.headers['Content-Disposition'] = 'attachment;filename=' + crs_key + '.csv;'
            return response.stream(export_table, chunk_size=10**6)

        # sort cr info with input field
        if sort:
            crs = sorted(crs, key=lambda x: x.get(sort_field), reverse=(sort_direction == 'descend'))

        # add export and refresh button
        form_vars = dict(start_date=request.vars.start_date, end_date=request.vars.end_date, phase_found=phase_found)
        export_href = URL(vars=dict(form_vars, export='xls'))
        btn_group.append(' ')
        btn_group.append(A('export', _class='btn btn-success form-control', _href=export_href, _target='_blank'))
        btn_group.append(' ')
        #refresh_href = URL(vars=dict(form_vars, refresh='true'))
        btn_group.append(A(SPAN(_class='glyphicon glyphicon-refresh'), _class='btn btn-warning form-control refresh'))
        # return all crs in a table
        table = TABLE(_class='table table-condensed table-striped table-hover', _style='white-space: nowrap',
                      _id='crs_table')
        # add table header
        tr = TR()
        tr.append(TH('ID', _class='fix-col'))
        for col in cols:
            if sort and col == sort_field:
                if sort_direction == 'descend':
                    tr.append(TH(SPAN(_class='glyphicon glyphicon-sort-by-attributes-alt'), ' ', col))
                else:
                    tr.append(TH(SPAN(_class='glyphicon glyphicon-sort-by-attributes'), ' ', col))
            else:
                tr.append(TH(col))
        table.append(THEAD(tr))
        # add table body
        tbody = TBODY()
        idx = 0
        for cr in crs:
            if not cr:
                continue
            idx += 1
            tr = TR(TD(idx))
            for col in cols:
                tr.append(TD(cr.get(col, '')))
            tbody.append(tr)
        table.append(tbody)

        return dict(form=form, table=table)

    response.flash = ''
    return dict(form=form)

