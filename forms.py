"""
Minimal forms implementation without wtforms/flask_wtf.
Provides the small API used by app.py:
 - Field classes with .data and (for SelectField) .choices
 - Form classes with validate_on_submit() and validate()
 - Support obj=... to prefill values and request.form reading
This keeps the app runnable without installing additional packages.
"""
from datetime import datetime
from flask import request

# --- Simple field types ----------------------------------------------------
class BaseField:
    def __init__(self, label='', validators=None):
        self.label = label
        self.validators = validators or []
        self.data = None
        self.errors = []

class StringField(BaseField):
    pass

class SelectField(BaseField):
    def __init__(self, label='', choices=None, validators=None):
        super().__init__(label=label, validators=validators)
        self.choices = choices or []

class IntegerField(BaseField):
    pass

class DateTimeField(BaseField):
    def __init__(self, label='', format='%Y-%m-%d %H:%M:%S', validators=None):
        super().__init__(label=label, validators=validators)
        self.format = format

# --- Simple validators (used internally by Form.validate) ------------------
class _Required:
    pass

class _Optional:
    pass

class _NumberRange:
    def __init__(self, min=None, max=None):
        self.min = min
        self.max = max

# Short aliases resembling wtforms naming
DataRequired = _Required
Optional = _Optional
NumberRange = _NumberRange

# --- Simple Form base -----------------------------------------------------
class SimpleForm:
    def __init__(self, obj=None):
        self._init_fields()
        self._prefill_from_obj(obj)
        self._prefill_from_request()

    def _init_fields(self):
        # subclasses may override to perform any extra initialization
        return

    def _prefill_from_obj(self, obj):
        if obj is None:
            return

    def _prefill_from_request(self):
        # For each attribute that's a BaseField, if there's a value in request.form use it.
        try:
            form_data = request.form
        except RuntimeError:
            # no request context (e.g., CLI); skip
            return

        for name, val in list(self.__dict__.items()):
            if isinstance(val, BaseField):
                raw = form_data.get(name)
                if raw is not None:
                    if isinstance(val, IntegerField):
                        try:
                            val.data = int(raw)
                        except Exception:
                            val.data = raw
                    elif isinstance(val, DateTimeField):
                        try:
                            val.data = datetime.strptime(raw, val.format)
                        except Exception:
                            val.data = raw
                    else:
                        val.data = raw

    def validate_on_submit(self):
        try:
            method = request.method
        except RuntimeError:
            method = None
        if method and method.upper() == 'POST':
            return self.validate()
        return False

    def validate(self):
        valid = True
        for name, val in list(self.__dict__.items()):
            if not isinstance(val, BaseField):
                continue
            val.errors = []
            has_required = any(isinstance(v, _Required) for v in (val.validators or []))
            range_validator = next((v for v in (val.validators or []) if isinstance(v, _NumberRange)), None)
            data = val.data

            if has_required:
                if data is None or (isinstance(data, str) and data.strip() == ''):
                    val.errors.append('This field is required.')

            if isinstance(val, IntegerField):
                if data is not None:
                    try:
                        ival = int(data)
                        val.data = ival
                        if range_validator:
                            if range_validator.min is not None and ival < range_validator.min:
                                val.errors.append(f'Number must be >= {range_validator.min}')
                            if range_validator.max is not None and ival > range_validator.max:
                                val.errors.append(f'Number must be <= {range_validator.max}')
                    except Exception:
                        val.errors.append('Invalid integer value.')

            if isinstance(val, DateTimeField):
                if data is not None and not isinstance(data, datetime):
                    try:
                        val.data = datetime.strptime(str(data), val.format)
                    except Exception:
                        val.errors.append(f'Invalid datetime, expected format {val.format}')

            if val.errors:
                valid = False
        return valid

# --- Application form classes used by app.py --------------------------------
class ProductForm(SimpleForm):
    def _init_fields(self):
        self.product_id = StringField('Product ID', validators=[DataRequired()])
        self.name = StringField('Name', validators=[DataRequired()])

# Location form
class LocationForm(FlaskForm):
    location_id = StringField('Location ID', [DataRequired()])
    name = StringField('Name', [DataRequired()])

# Movement form
class MovementForm(FlaskForm):
    movement_id = StringField('Movement ID', [DataRequired()])
    # optional timestamp, format YYYY-mm-dd HH:MM:SS
    timestamp = DateTimeField('Timestamp (YYYY-mm-dd HH:MM:SS)', format='%Y-%m-%d %H:%M:%S', validators=[Optional()])
    product_id = SelectField('Product', choices=[], validators=[DataRequired()])
    from_location = SelectField('From', choices=[], validators=[Optional()])
    to_location = SelectField('To', choices=[], validators=[Optional()])
    qty = IntegerField('Quantity', [DataRequired(), NumberRange(min=1)])
    # Accept optional timestamp (string parsed by app or left as None)
    timestamp = DateTimeField('Timestamp', format='%Y-%m-%d %H:%M:%S', validators=[Optional()])
    product_id = SelectField('Product', choices=[], validators=[DataRequired()])
    from_location = SelectField('From', choices=[], validators=[Optional()])
    to_location = SelectField('To', choices=[], validators=[Optional()])
    qty = IntegerField('Quantity', [DataRequired(), NumberRange(min=1)])
    timestamp = DateTimeField('Timestamp (YYYY-mm-dd HH:MM:SS)', format='%Y-%m-%d %H:%M:%S', validators=[Optional()])
    from_location = SelectField('From Location', validators=[Optional()], choices=[])
    to_location = SelectField('To Location', validators=[Optional()], choices=[])
    product_id = SelectField('Product', validators=[DataRequired()], choices=[])
    qty = IntegerField('Quantity', validators=[DataRequired()])
    submit = SubmitField('Save')
