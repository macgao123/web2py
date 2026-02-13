# -*- coding: utf-8 -*-
__author__ = 'yanzhizh'

from gluon import *
from gluon.html import *
import uuid

DEFAULT = lambda x=None, y=None: None


class JSONForm(DIV):
    def __init__(self, json_data=None, new_func=DEFAULT, edit_func=DEFAULT, delete_func=DEFAULT, import_func=DEFAULT,
                 export_func=DEFAULT, searchable=True, paginate=10):
        self.request = current.request
        self.session = current.session
        self.response = current.response
        self.uuids = []

        self.forms = {'new_form': {'form': new_func, 'name': 'New Entry', 'icon': 'plus',
                                   'title': 'New Entry', 'class': 'btn btn-default'},
                      'import_form': {'form': import_func, 'name': 'Import', 'icon': 'import',
                                      'title': 'Import From', 'class': 'btn btn-default'},
                      'export_form': {'form': export_func, 'name': 'Export', 'icon': 'export',
                                      'title': 'Export To', 'class': 'btn btn-default'},
                      'view_form': {'form': self.view_func, 'name': '', 'icon': 'eye-open',
                                    'title': 'View', 'class': 'btn btn-info btn-xs'},
                      'edit_form': {'form': edit_func, 'name': '', 'icon': 'edit',
                                    'title': 'Edit', 'class': 'btn btn-warning btn-xs'},
                      'delete_form': {'form': delete_func, 'name': '', 'icon': 'trash',
                                      'title': 'Delete', 'class': 'btn btn-danger btn-xs'},
                      'column_form': {'form': self.column_func, 'name': 'Columns', 'icon': 'filter',
                                      'title': 'Selected Columns:', 'class': 'btn btn-primary btn-xs'}}

        # get columns
        try:
            self.columns = []
            self.fix_columns = []
            self.selected_columns = []
            self.json_data = json_data or []
            first_record = json_data[0]
            self.columns = list(set(first_record.keys()) - set(['table_keys', 'id']))
            self.fix_columns = list(set(first_record['table_keys']) & set(self.columns))
            self.sorted_columns = self.fix_columns + list(set(self.columns) - set(self.fix_columns))
            if self.request.vars.cols_list is not None:
                self.selected_columns = self.request.vars.cols_list.split()
            else:
                self.selected_columns = list(set(self.columns) - set(self.fix_columns))
        except:
            pass

        # filter input data with keywords
        if searchable:
            self.search_form = self.search_func()
        else:
            self.selected_data = self.json_data
            self.search_form = None
            self.keywords = ''

        # generate page related elements
        try:
            self.record_num = len(self.selected_data)
            self.paginate = paginate
            self.display_pages = 7
            self.total_pages = (self.record_num + self.paginate - 1)/self.paginate
            self.page = min(max(int(self.request.vars.page or 1), 1), self.total_pages)
        except ValueError:
            self.page = 1
        finally:
            self.request.vars.page = self.page
            self.start_page = max(self.page - self.display_pages/2, 1)
            self.end_page = min(self.start_page + self.display_pages - 1, self.total_pages)
            self.start_page = max(1, min(self.end_page - self.display_pages + 1, self.start_page))
            self.first_entry = max((self.page - 1) * self.paginate, 0)
            self.last_entry = min(self.page * self.paginate, self.record_num)
            self.page_form = self.page_func()
            self.pagination = self.pagination_func()

        try:
            self.action = self.request.args[0]
        except IndexError:
            self.action = None

        self.searchable = searchable
        self.active_modal_id = None
        self.panel = None
        self.panel_func()

    def uuid(self):
        uid = uuid.uuid4()
        while uid in self.uuids:
            uid = uuid.uuid4()
        return str(uid)

    def get_vars(self):
        ret_vars = {}
        for key in self.request.vars:
            if key.startswith('_'):
                continue
            ret_vars[key] = self.request.vars[key]
        return ret_vars

    def search_func(self):
        self.keywords = self.request.vars.keywords or ''
        self.selected_data = []
        keyword_list = self.keywords.split()
        for item in self.json_data:
            for keyword in keyword_list:
                if keyword not in str(item):
                    item = None
                    break
            if item is not None:
                self.selected_data.append(dict(item))

        input_group = DIV(_class='input-group')
        for var_key in self.request.vars:
            if var_key not in ['keywords', 'page'] and not var_key.startswith('_'):
                input_group.append(INPUT(_name=var_key, _type='hidden', _value=self.request.vars[var_key]))
        input_group.append(INPUT(_class='form-control search', _name='keywords', _type='search',
                                 _value=self.keywords))
        input_group.append(SPAN(_class='input-group-addon'))
        input_group.append(BUTTON(self.icon('search'),  _class='form-control btn btn-default', _type='submit'))
        action = URL(args=self.request.args)
        return FORM(DIV(input_group, _class='form-group'),
                    _class='form-inline pull-right', _action=action, _method='GET')

    def view_func(self, formname, data_dict):
        keyfilter = lambda x: None if x in ['id', 'table_keys'] else x
        return BEAUTIFY(data_dict, _class="table table-condensed", keyfilter=keyfilter)

    def column_func(self, formname):
        column_fields = map(lambda x: Field('{0}_iscol'.format(x), 'boolean', label=x,
                                            default=(x in self.selected_columns)),
                            list(set(self.columns) - set(self.fix_columns)))
        form = SQLFORM.factory(*column_fields, formstyle='bootstrap3_stacked')
        if form.process(formname=formname).accepted:
            self.request.vars['cols_list'] = ','.join(map(lambda x: x[:-6],
                                                          filter(lambda y: form.vars[y] is True, form.vars.keys())))
        return form

    def modal_form(self, name, formname, data_dict=None):
        ret_form = DIV(_class='inline')
        modal_id = self.uuid()
        form_def = self.forms.get(name)
        if form_def is None:
            return ret_form

        try:
            if data_dict is not None:
                form = form_def['form'](formname, data_dict)
            else:
                form = form_def['form'](formname)
            if form is None:
                return ret_form
            for var_key in form.fields:
                self.request.vars.pop(var_key, None)
            if self.action == name and form.errors: # not redirect
                self.active_modal_id = modal_id
            for var_key in self.request.vars:
                if not var_key.startswith('_'):
                    form.append(INPUT(_name=var_key, _type='hidden', _value=self.request.vars[var_key]))
            form['_action'] = URL(args=[name])
        except TypeError:  # form_def is not dict
            return ret_form
        except KeyError:  # form not exist in form_def
            return ret_form
        except AttributeError:  # it is not a real form
            pass

        try:
            ret_form.append(BUTTON(self.icon(form_def['icon']), ' ', form_def['name'], _class=form_def['class'],
                                   data={'toggle': 'modal', 'target': '#{0}'.format(modal_id)}))
            ret_form.append(self.modal(modal_id, form_def['title'], form))
        except KeyError:
            pass

        return ret_form

    def active_modal(self):
        return self.active_modal_id

    def panel_func(self):
        panel_head = DIV(_class='panel-heading')
        # define new, import and export button
        buttons = ['new_form', 'import_form', 'export_form']
        for button in buttons:
            panel_head.append(self.modal_form(button, button))
            # separate each button with blank
            panel_head.append(SPAN(' '))

        # define search form
        panel_head.append(self.search_form)
        # define table for input json data
        panel_body = DIV(self.table_func(), _class='panel-body')
        panel_footer = DIV(self.pagination, self.page_form, _class='panel-footer')
        self.panel = DIV(panel_head, panel_body, panel_footer, _class='panel panel-default bs3')

    def table_func(self):
        table = TABLE(_class="table table-condensed table-striped table-hover")

        # add table header
        tr = TR()
        # columns filter button
        tr.append(TH(self.modal_form('column_form', 'column_form'), _class='fix-col'))
        for column in self.fix_columns + self.selected_columns:
            tr.append(TH(column))
        # add operation buttons column
        tr.append(TH('Operation'))
        table.append(THEAD(tr))

        # add table body
        tbody = TBODY()
        if len(self.selected_data) == 0:
            tbody.append(H1('No record!'))
        for index in range(self.first_entry, self.last_entry):
            tr = TR(TD(index, _class='fix-col'))
            for column in self.fix_columns + self.selected_columns:
                tr.append(TD(BEAUTIFY(self.selected_data[index][column])))
            tr.append(TD(self.modal_form('view_form', 'view_form_{0}'.format(index), self.selected_data[index]),
                         SPAN(' '),
                         self.modal_form('edit_form', 'edit_form_{0}'.format(index), self.selected_data[index]),
                         SPAN(' '),
                         self.modal_form('delete_form', 'delete_form_{0}'.format(index), self.selected_data[index])))
            tbody.append(tr)
        table.append(tbody)

        return table

    def page_func(self):
        input_group = DIV(_class='input-group')
        for var_key in self.request.vars:
            if var_key != 'page':
                input_group.append(INPUT(_name=var_key, _type='hidden', _value=self.request.vars[var_key]))
        input_group.append(SPAN('{0}/{1} records on Page'.format(min(self.paginate*self.page, self.record_num),
                                                                 self.record_num), _class='input-group-addon'))
        input_group.append(INPUT(_class='form-control number page-number', _type='number', _name='page',
                                 _min='1', _max=self.total_pages, _value=self.page))
        input_group.append(SPAN(_class='input-group-addon'))
        input_group.append(BUTTON('Go', _class='form-control btn btn-default', _type='submit'))
        action = URL(args=self.request.args)
        return FORM(DIV(input_group, _class='form-group'),
                    _class='form-inline pull-right', _action=action, _method='GET')

    def modal(self, modal_id, title, body):
        modal_header = DIV(_class='modal-header')
        modal_header.append(BUTTON(SPAN('×', **{'_aria-hidden': 'true'}),
                                   SPAN('Close', _class='sr-only'),
                                   type='button', _class='close', data={'dismiss': 'modal'}))
        modal_body = DIV(body, _class='modal-body')
        modal_footer = DIV(BUTTON('Close', _type='button', _class='btn btn-default', data={'dismiss': 'modal'}),
                           _class='modal-footer')
        modal_dialog = DIV(DIV(modal_header, modal_body, modal_footer, _class='modal-content'), _class='modal-dialog')
        return DIV(modal_dialog, _class='modal fade', _id=modal_id, _tabindex='-1', _role='dialog',
                   **{'_aria-labelledby': modal_id, '_aria-hidden': 'true'})

    def page_url(self, page):
        get_variables = dict(self.request.vars)
        get_variables.update({'page': page})
        return URL(args=self.request.args, vars=get_variables)

    def pagination_func(self):
        page = UL(_class='pagination')
        if self.start_page == 1:
            page.append(LI(A(self.icon('chevron-left'), _href=self.page_url(self.start_page)), _class='disabled'))
        else:
            page.append(LI(A(self.icon('chevron-left'), _href=self.page_url(self.start_page-1))))
        for page_num in range(self.start_page, self.end_page+1):
            if page_num == self.page:
                page.append(LI(A(page_num, _href=self.page_url(page_num)), _class='active'))
            else:
                page.append(LI(A(page_num, _href=self.page_url(page_num))))
        if self.end_page == self.total_pages:
            page.append(LI(A(self.icon('chevron-right'), _href=self.page_url(self.end_page)), _class='disabled'))
        else:
            page.append(LI(A(self.icon('chevron-right'), _href=self.page_url(self.end_page+1))))

        return page

    def icon(self, name, add_class=None):
        add_class = ' {0}'.format(add_class) if (add_class is not None) else ''
        return SPAN(_class='glyphicon glyphicon-{0}{1}'.format(name, add_class)) if (name is not None) else None

    def xml(self):
        return self.panel.xml()


class AJAXForm(DIV):
    pass