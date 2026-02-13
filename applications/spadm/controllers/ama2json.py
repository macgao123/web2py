# -*- coding: utf-8 -*-
# this file is released under public domain and you can use without limitations

import os
import os.path
import json
import uuid
import re
from applications.spadm.modules.bs3html import JSONForm

#########################################################################
## This is a sample controller
## - index is the default action of any application
## - user is required for authentication and authorization
## - download is for downloading files uploaded in the db (does streaming)
## - api is an example of Hypermedia API support and access control
#########################################################################

def user():
    """
    exposes:
    http://..../[app]/default/user/login
    http://..../[app]/default/user/logout
    http://..../[app]/default/user/register
    http://..../[app]/default/user/profile
    http://..../[app]/default/user/retrieve_password
    http://..../[app]/default/user/change_password
    http://..../[app]/default/user/manage_users (requires membership in
    use @auth.requires_login()
        @auth.requires_membership('group name')
        @auth.requires_permission('read','table name',record_id)
    to decorate functions that need access control
    """
    return dict(form=auth())


@request.restful()
def rest():
    response.view = 'ama2json/rest.json'

    def POST(*args, **vars):
        ret_dict = dict()
        ret_dict['data'] = list()

        def split_ama(ama_str):
            key_list = list()
            field_key = None
            field_value = list()
            ama_pattern = re.compile('(=|,|\(|\))')
            ama_result_list = list()
            while True:
                search_result = ama_pattern.search(ama_str)
                if search_result is None:
                    break
                if search_result.group(0) == '=':
                    if field_value:
                        ama_result_list.append(key_list + [field_key] + [','.join(field_value)])
                        field_value = list()
                    field_key = ama_str[:search_result.start()]
                elif search_result.group(0) == '(':
                    field_key is not None and key_list.append(field_key)
                elif search_result.group(0) == ')':
                    if field_key is not None:
                        field_value.append(ama_str[:search_result.start()])
                        ama_result_list.append(key_list + [field_key] + [','.join(field_value)])
                        field_key = None
                        field_value = list()
                    key_list and key_list.pop()
                elif search_result.group(0) == ',':
                    field_key is not None and field_value.append(ama_str[:search_result.start()])
                ama_str = ama_str[search_result.end():]
            if ama_str:
                errors = ['failed to parse {0} in AMA log'.format(ama_str)]
            else:
                errors = list()
            return dict(ama_list=list(ama_result_list), errors=list(errors))

        def tojson(ama_list, ama_type, ama_padding='0'):
            ama_errors = list()
            ama_dict = {'struct_code': '0{0}c'.format(ama_type)}
            for ama_item in ama_list:
                try:
                    err_msg = lambda: 'type={0}, field_list={1}'.format(ama_type, ','.join(ama_item))
                    rule_query = lambda x: (db.convert_rule.ama_type == ama_type) & (db.convert_rule.field_name == x)
                    bcd = lambda x, y, z: 'f'*(y+1) if x == '' else (ama_padding*y)[:y-len(x)] + x + z
                    ebcd = lambda x, y, z: x + (' '*y)[:y-len(x)]
                    encode_ama = dict(bcd=bcd, ebcd=ebcd)
                    encode_length = lambda x: ('ebcd', int(x[4:])) if x.lower().startswith('ebcd') \
                        else ('bcd', int(x[3:])*2-1)

                    rule = db(rule_query(ama_item)).select().first()
                    rule = db(rule_query(ama_item[:-1])).select().first() if rule is None else rule
                    field = rule.field_def
                    ama_value = ama_item[-1] if field['low'].get('value') is None else field['low'].get('value')
                    try:
                        value_len = int(field['length'])
                        ama_value = ama_value[:value_len] if value_len > 0 else ama_value[value_len:]
                    except Exception, e:
                        pass
                    for key in ['low', 'high', 'extra']:
                        if not field.get(key):
                            break
                        encode, length = encode_length(field[key]['length'])
                        if ';' in ama_value:
                            value = ama_value.split(';')[-1][-length:]
                            ama_value = ';'.join(ama_value.split(';')[:-1])
                        else:
                            value = ama_value[-length:]
                            ama_value = ama_value[:-length]
                        if len(value) < length and ama_padding in ['f', 'F']:
                            end_char = 'd'
                        else:
                            end_char = 'c'
                        ama_dict[field[key]['name']] = encode_ama[encode](value, length, end_char)
                except AttributeError:  # can not get rule from database
                    ama_errors.append('no rule to convert {0}'.format(err_msg()))
                except KeyError:  # rule definition is invalid
                    ama_errors.append('convert rule is invalid for {0}'.format(err_msg()))
                except TypeError:
                    ama_errors.append('Field type is not support for {0}'.format(err_msg()))
                except ValueError:
                    ama_errors.append('Field length is invalid for {0}'.format(err_msg()))
            return dict(ama_json=json.dumps(ama_dict), errors=list(ama_errors))

        errors = dict()
        if vars.get('padding') not in ['0', 'f']:
            errors['padding'] = 'padding character should only be 0 or f'
        elif vars.get('result_file') is None or len(vars.get('result_file').strip()) == 0:
            errors['ama_result'] = 'result file should not be empty)'
        if errors:
            return dict(errors=errors, data=list())

        ama_index = 0
        ama_pattern = re.compile('(Request_Generate_AMA_Record|Request_Generate_Account_AMA_record)')
        ama_type_dict = {'Request_Generate_AMA_Record': 5000, 'Request_Generate_Account_AMA_record': 5004}
        for line in vars.get('result_file').splitlines():
            line = line.strip()
            if line == '':
                continue
            search_result = ama_pattern.search(line)
            if search_result:
                ama_index += 1
                ama_type = ama_type_dict.get(search_result.group(0))
                ama_split = split_ama(line[search_result.end():])
                ama_json = tojson(ama_split['ama_list'], ama_type, vars.get('padding'))
                if ama_split['errors'] or ama_json['errors']:
                    errors['AMA{0}'.format(ama_index)] = ama_split['errors'] + ama_json['errors']
                line = line[:search_result.start()] + 'AMAJSON' + ama_json['ama_json']
            ret_dict['data'].append(line)
        
        ret_dict.update(dict(errors=errors) if errors else dict())
        
        return dict(ret_dict)

    return locals()


def index():
    form = SQLFORM.factory(
        Field('padding', 'string', label='AMA Padding', default='0', requires=IS_IN_SET(['0', 'f']), widget=SQLFORM.widgets.options.widget),
        Field('result_file', 'text', label='Input Result', requires=IS_NOT_EMPTY()),
        formstyle='bootstrap3_stacked', _id='ama_result_form')
    
    input_panel  = DIV(DIV(H4('AMA Result Input:'),  _class='panel-heading'), DIV(form, _class='panel-body'), _class='panel panel-default')
    output_panel = DIV(DIV(H4('AMA Result Output:'), _class='panel-heading'), DIV(DIV(_id='ama_output'), _class='panel-body'), _class='panel panel-default')
    
    ama_conversion = DIV(DIV(DIV(input_panel, _class='col-md-6'), DIV(output_panel, _class='col-md-6'), _class='row'), _class='container-fluid')
    
    submit_js = '''$("#ama_result_form").submit(function() {{
        $.ajax({{
            type: "POST",
            url: "{0}",
            data: $("[name=padding]").serialize() + "&" + $("[name=result_file]").serialize(),
            dataType: "json",
            success: function(data) {{
                if(typeof data.errors === 'undefined'){{
                    $("#ama_output").html("AMA JSON:<pre>"+data.data.join('\\r')+"</pre>")
                }} else {{
                    $("#ama_output").html("Errors:<pre>"+JSON.stringify(data.errors, undefined, 4)+"</pre>AMA JSON:<pre>"+data.data.join('\\r')+"</pre>")
                }}
            }}
        }});
        return false;
    }});'''.format(URL('rest'))
    
    response.view = 'ama2json/index.html'
    
    return dict(ama_conversion=ama_conversion, submit_js=XML(submit_js))


@auth.requires_membership('amaadmin')
def convert_rule():
    def process_new(formname):
        field_def_list = map(lambda x: '{0[field_name]},{0[structure_code]}'.format(x),
                             db(~db.ama_layout.field_name.like('%Overflow')).select().as_list())
        field_def_list.sort()
        form = SQLFORM.factory(Field('ama_type', 'integer', label='AMA Type', default=5000,
                                     requires=IS_IN_SET([5000, 5004]), widget=SQLFORM.widgets.options.widget),
                               Field('field_name', 'string', label='Field Key List', requires=IS_NOT_EMPTY()),
                               Field('field_def', 'string', label='Field Definition',
                                     requires=IS_IN_SET(field_def_list), default=field_def_list and field_def_list[0],
                                     widget=SQLFORM.widgets.options.widget),
                               Field('convert_value', 'string', label='Field Convert List'),
                               formstyle='bootstrap3_stacked', submit_button='New')
        if form.process(formname=formname).accepted:
            field_def = dict()
            try:
                # field name get from the form is like "<ama_type>,<field_name>"
                qry = lambda x: (db.ama_layout.structure_code == form.vars.ama_type) & (db.ama_layout.field_name == x)
                field_length = lambda x: 'EBCD{0}'.format(x.field_length) if x.field_type > 0 \
                    else 'BCD{0}'.format(x.field_length)

                field_name = form.vars.field_def.split(',')[0]
                field_name_list = field_name.split('_')
                if field_name_list[-1] in ['Low32', 'High32', 'Identity']:
                    name_field = lambda x: '_'.join(field_name_list[:-1]+[x])
                    field_dict = {'low': db(qry(name_field('Low32'))).select().first(),
                                  'high': db(qry(name_field('High32'))).select().first(),
                                  'extra': db(qry(name_field('Identity'))).select().first()}
                    if field_dict['low'] is None and field_dict['extra'] is not None:
                        field_dict['low'] = field_dict['extra']
                        field_dict['extra'] = None
                else:
                    field_dict = {'low': db(qry(field_name)).select().first(),
                                  'high': db(qry(field_name+'_Overflow')).select().first()}
                for key in field_dict:
                    if not field_dict[key]:
                        continue
                    field_def[key] = dict(name=field_dict[key].field_name, length=field_length(field_dict[key]))
                    if key == 'low' and form.vars.convert_value:
                        field_def[key]['value'] = form.vars.convert_value
            except AttributeError:  # can't get field_def or field_overflow_def
                pass
            except IndexError:  # can't get field    name form form.vars
                pass
            if field_def:
                new_data = {'ama_type': form.vars.ama_type, 'field_name': form.vars.field_name.split(','),
                            'field_def': field_def}
                query = (db.convert_rule.ama_type == form.vars.ama_type) & (db.convert_rule.field_name == field_name)
                db.convert_rule.update_or_insert(query, **new_data)
        return form

    def process_edit(formname, data_dict):
        field_name = ','.join(data_dict['field_name'])
        form = SQLFORM.factory(Field('ama_type', 'integer', label='AMA Type', default=data_dict['ama_type'],
                                     requires=IS_IN_SET([5000, 5004]), widget=SQLFORM.widgets.options.widget),
                               Field('field_name', 'list:string', label='AMA Key List', default=field_name,
                                     requires=IS_NOT_EMPTY(), widget=SQLFORM.widgets.string.widget),
                               Field('field_def', 'json', label='AMA Definition',
                                     default=data_dict['field_def']),
                               formstyle='bootstrap3_stacked', submit_button='Modify')
        if form.process(formname=formname).accepted:
            new_data = {'ama_type': form.vars.ama_type, 'field_name': form.vars.field_name.split(','),
                        'field_def': form.vars.field_def}
            query = (db.convert_rule.ama_type == new_data['ama_type']) & \
                    (db.convert_rule.field_name == new_data['field_name'])
            entry_id_list = map(lambda x: int(x.id), db(query).select())
            if data_dict['id'] in entry_id_list or not entry_id_list:
                db.convert_rule.update_or_insert(db.convert_rule.id == data_dict['id'], **new_data)
            else:
                form.errors.field_name = 'Entry with ama_type={0[ama_type]} and ' \
                                         'field_name={0[field_name]} already exist'.format(new_data)
                response.flash = ''
        return form

    def process_delete(formname, data_dict):
        form = SQLFORM.factory(formstyle='bootstrap3_stacked', submit_button='Delete')
        if form.process(formname=formname).accepted:
            db(db.convert_rule.id == data_dict['id']).delete()
        return form

    data_list = db(db.convert_rule).select(orderby=db.convert_rule.id).as_list()
    json_form = JSONForm(data_list, new_func=process_new, edit_func=process_edit, delete_func=process_delete)
    if json_form.action is not None and json_form.active_modal() is None:
        redirect(URL(vars=json_form.get_vars()))
    else:
        return dict(json_form=json_form, active_modal=json_form.active_modal())


@auth.requires_membership('amaadmin')
def ama_layout():
    form = SQLFORM.factory(Field('layout_file', 'upload', label='Update AMA layout from a file',
                                 uploadfolder=upload_folder, requires=IS_NOT_EMPTY()),
                           formstyle=SQLFORM.formstyles.bootstrap3_stacked)
    if form.process().accepted:
        structure_code = None
        seq_num = 1
        response.flash = ''
        try:
            layout_file = os.path.join(upload_folder, form.vars.layout_file)
            # process layout file and add related entry into ama_layout table in database
            if os.path.isfile(layout_file):
                os.remove(layout_file)
            for line in request.vars.layout_file.value.split('\n'):
                line = line.strip()
                if not line:
                    continue
                field_list = line.split()
                if seq_num == 1 and len(field_list) == 2:
                    structure_code = int(field_list[0])
                elif structure_code and len(field_list) == 3:
                    query = (db.ama_layout.seq_num == seq_num) & (db.ama_layout.structure_code == structure_code)
                    new_data = dict(seq_num=seq_num, structure_code=structure_code, field_length=field_list[0],
                                    field_type=field_list[1], field_name=field_list[2])
                    db.ama_layout.update_or_insert(query, **new_data)
                    seq_num += 1
                else:
                    raise IOError
            if structure_code is None:
                raise IOError
            response.flash = 'AMA layout is updated successfully from the layout file'
        except ValueError:
            form.errors['layout_file'] = 'Invalid AMA structure code "{0}"'.format(field_list[1])
        except IOError:
            form.errors['layout_file'] = 'Invalid layout file ' + request.vars.layout_file.filename

    form_grid = SQLFORM.grid(db.ama_layout, user_signature=False, formstyle=SQLFORM.formstyles.bootstrap3_inline,
                             exportclasses=export_classes, maxtextlength=50, paginate=10)
    return dict(form=form, form_grid=form_grid)


def bs3():
    return dict()