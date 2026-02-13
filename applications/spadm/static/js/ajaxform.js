/**
 * Created by yanzhizh on 12/29/2014.
 */

/*
event list:
new
view
edit
delete
import
export
search
refresh
select
multieselect
deselect
 */
(function($){
    String.prototype.format = function() {
        var str = this;
        for (var i = 0; i < arguments.length; i++) {
            var reg = new RegExp("\\{" + i + "\\}", "gm");
            str = str.replace(reg, arguments[i]);
        }
        return str;
    }

    $.widget('sp.bsbase', {
        options: {
            style: 'bs3',
            eventMap: {},
            widgets: {}
        },
        widgetEventPrefix: 'sp',
        subscribeEvent: function() {
            this._on( this.element, this.options.eventMap);
            return this
        },
        spread: function(event, data) {
            if (event.type in this.options.eventMap && this.options.eventMap[event.type] != this.spread) {
                this._trigger(event.type, event, data);
            } else {
                var widget;
                for (widget in this.options.widgets) {
                    if (typeof this.options.widgets[widget].spread !== 'undefined') {
                        this.options.widgets[widget].spread(event, data);
                    }
                }
            }
            return this
        },
        _create: function() {
            this.subscribeEvent()
            return this
        },
        _destroy: function() {
            var event;
            for (event in this.options.eventMap) {
                this._off(this.element, event);
            }
            this.element.empty();
            return this
        },
        _setOption: function( key, value ) {
            this._super( key, value );
            if ( key === "disabled" ) {
                this._setupDisabled(value)
            }
            return this
        }
    });

    $.widget('sp.bsbtn', $.sp.bsbase, {
        options: {
            name: '',
            text: '',
            icon: 'glyphicon',
            classes: 'btn btn-default',
            size: null,
            disabled: false,
            select: false,
            multiselect: false
        },
        widgetEventPrefix: 'sp',
        subscribeEvent: function() {
            this.options.eventMap = $.extend({}, this.options.eventMap, {
                click: function (event, data) {
                    this._trigger(this.options.name, event, {name: this.options.name});
                },
                select: function (event, data) {
                    if (this.options.select === true || this.options.select === true) {
                        this.enable();
                    }
                },
                multiselect: function (event, data) {
                    if (this.options.select === true) {
                        this.disable();
                    } else if (this.options.select === true) {
                        this.enable();
                    }
                },
                deselect: function (event, data) {
                    if (this.options.select === true || this.options.select === true) {
                        this.disable();
                    }
                }
            });
            this._super();
            return this
        },
        _setupDisabled: function( disabled ) {
            if (disabled === true) {
                this.element.addClass('disabled')
            } else {
                this.element.removeClass('disabled')
            }
            this.options.disabled = disabled;
            return this
        },
        _create: function(){
            this.element.append('<span class="{0}"></span>'.format(this.options.icon))
            this.element.addClass(this.options.classes)
            if (this.options.size) {
                this.element.addClass(this.options.size)
            }
            this.element.append(' {0}'.format(this.options.text))
            if (this.options.disabled == true) {
                this.disable()
            }
            this._super()
            return this;
        },
        _destroy: function() {
            this.element.removeClass(this.options.classes);
            if (this.options.size) {
                this.element.removeClass(this.options.size);
            }
            if (this.options.disabled) {
               this.element.removeClass('disabled');
            }
            this._super();
            return this
        }
    });

    $.widget('sp.bsform', $.sp.bsbase, {
        options: {
            layout: 'horizontal'
        },
        widgetEventPrefix: 'sp',
        _create: {
            //this.element =
        }
    });

    $.widget('sp.bsmodal', $.sp.bsbase, {});

    $.widget('sp.bstable', $.sp.bsbase, {
        options: {
            classes: 'table table-condensed table-striped table-hover'
        },
        widgetEventPrefix: 'sp',
        _create: function() {
            this.element.addClass(this.options.classes)
            this._super()
            return this
        }
    });

    $.widget('sp.bsajaxtable', $.sp.bsbase, {
        options: {},
        widgetEventPrefix: 'sp',
        subscribeEvent: function() {
            this.options.eventMap = $.extend({}, this.options.eventMap, {
                spselect: this.spread,
                spmultiselect: this.spread,
                spdeselect: this.spread
            });
            this._super();
            return this
        },
        _create: function() {
            this.element.addClass('panel panel-default');
            //panel head
            var panel_head = $('<div class="panel-heading"></div>').appendTo(this.element);
            var buttons = [
                {text: 'View', name: 'view', icon: 'glyphicon glyphicon-eye-open', disabled: true, select: true},
                {text: 'New', name: 'new', icon: 'glyphicon glyphicon-plus'},
                {text: 'Edit', name: 'edit', icon: 'glyphicon glyphicon-edit', disabled: true, select: true},
                {text: 'Delete', name: 'delete', icon: 'glyphicon glyphicon-trash', disabled: true, multiselect: true},
                {text: 'Import', name: 'import', icon: 'glyphicon glyphicon-import'},
                {text: 'Export', name: 'export', icon: 'glyphicon glyphicon-export'}
            ];
            for (var i=0; i<buttons.length; i++) {
                var name = buttons[i].name;
                var btn = $('<button></button>').bsbtn(buttons[i]);
                this.options.widgets[name] = btn.bsbtn('instance');
                btn.appendTo(panel_head);
                $('<span> </span>').appendTo(panel_head);
                this.options.eventMap['sp'+name] = this.spread;
            }
            //panel body
            var panel_body = $('<div class="panel-body"></div>').appendTo(this.element);
            var table = $('<table></table>').bstable();
            this.options.widgets['table'] = table.bstable('instance');
            table.appendTo(panel_body);
            this._super();
            return this;
        },
        _destroy: function() {
            this.element.removeClass('panel panel-default');
            this._super();
            return this;
        }
    })

    $.widget( "taoter.bs3table", {
        options: {
            value: 0,
            readonly: true,
            display_pages: 7,
            page_records: 10,
            icon_new: 'glyphicon glyphicon-plus',
            icon_edit: 'glyphicon glyphicon-edit',
            icon_delete: 'glyphicon glyphicon-trash',
            icon_import: 'glyphicon glyphicon-import',
            icon_export: 'glyphicon glyphicon-export',
            icon_view: 'glyphicon glyphicon-eye-open',
            icon_filter: 'glyphicon glyphicon-filter',
            icon_search: 'glyphicon glyphicon-search',
            icon_left: 'glyphicon glyphicon-chevron-left',
            icon_right: 'glyphicon glyphicon-chevron-right'
        },
        ids: {},

        _page: function(first_record, total_records) {
            var total_pages = Math.ceil(Math.max(total_records + 1, 0) / this.options.page_records);
            var page = Math.ceil(Math.max(first_record + 1, 0) / this.options.page_records);
            var start_page = Math.max(page - Math.floor(this.options.display_pages/2), 1);
            var end_page = Math.min(start_page + this.options.display_pages - 1, total_pages);
            start_page =  Math.max(1,  Math.min(end_page - this.options.display_pages + 1, start_page));
            var page_list = '';
            var left = '<a>{0}</a>'.format(this._icon('left'));
            if (start_page == 1) {
                page_list += '<li class="disabled">{0}</li>'.format(left);
            } else {
               page_list += '<li>{0}</li>'.format(left);
            }
            for (var i=start_page; i<=end_page; i++) {
                if (i==page) {
                    page_list += '<li class="active"><a>{0}</a></li>'.format(i)
                } else {
                    page_list += '<li><a>{0}</a></li>'.format(i)
                }
            }
            var right = '<a>{0}</a>'.format(this._icon('right'));
            if (end_page == total_pages) {
                page_list += '<li class="disabled">{0}</li>'.format(right);
            } else {
               page_list += '<li>{0}</li>'.format(right);
            }
            var pagination = '<ul class="pagination">{0}</ul>'.format(page_list);

            var icon =  this._icon('search');
            var page_prefix_addon = '<span class="input-group-addon">{0}/{1} records on Page</span>'.format(first_record, total_records)
            var page_input = '<input class="form-control number page-number" min="{0}" max="{1}" name="page" type="number" value="{2}"/>'.format(Math.min(total_pages, 1), total_pages, page);
            var page_postfix_addon = '<span class="input-group-addon"></span>';
            var page_submit = '<button class="form-control btn btn-default" type="submit">Go</button>';
            var page_input_group = '<div class="input-group">{0}{1}{2}{3}</div>'.format(page_prefix_addon, page_input, page_postfix_addon, page_submit);
            var page_form_group = '<div class="form-group">{0}</div>'.format(page_input_group);
            var page_form = '<form class="form-inline pager pull-right">{0}</form>'.format(page_form_group)
            return  $('{0} {1}'.format(pagination, page_form));
        },

        _icon: function(operation) {
            var icon_class = this.options['icon_' + operation.toLowerCase()];
            return '<span class="{0}"></span>'.format(icon_class);
        },
        _button: function(operation, classes) {
            classes = typeof classes !== 'undefined' ? classes : 'btn btn-default'
            var separator = '<span> </span>';
            var icon = this._icon(operation);
            var btn = $('<button class="{0}">{1} {2}</button>{3}'.format(classes, icon, operation, separator));
            return btn;
        },

        _search_form: function() {
            var icon =  this._icon('search');
            var search_input = '<input class="form-control search" type="serach"/>';
            var search_addon = '<span class="input-group-addon"></span>';
            var search_submit = '<button class="form-control btn btn-default" type="submit">{0}</button>'.format(icon);
            var input_group = '<div class="input-group">{0}{1}{2}</div>'.format(search_input, search_addon, search_submit);
            var form_group = '<div class="form-group">{0}</div>'.format(input_group);
            return  $('<form class="form-inline pull-right">{0}</form>'.format(form_group));
        },

        _table: function() {
            filter_button = this._button('Filter', 'btn btn-primary btn-xs')
            var thead = '<thead>{0}</thead>'
            var tbody = '<tbody>{0}</tbody>'
            var table = '<table class="table table-condensed table-striped table-hover">{0}{1}</table>'.format(thead, tbody)
            return $(table)
        },

        _create: function() {
            var panel = $('<div class="panel panel-default"></div>').appendTo(this.element);
            var panel_head = $('<div class="panel-heading"></div>').appendTo(panel);
            var buttons = new Array('View', 'New', 'Edit', 'Delete', 'Import', 'Export');
            for (var i=0; i<buttons.length; i++) {
                this._button(buttons[i]).appendTo(panel_head);
            };
            var search_form = this._search_form().appendTo(panel_head)

            var panel_body = $('<div class="panel-body"></div>').appendTo(panel)
            var table = this._table().appendTo(panel_body)
            var pagination = this._page(5, 100).appendTo(panel_body)
        }
    });
})(jQuery);
