from django import forms

# Gujarat locations for dropdown - Only locations with actual data
GUJARAT_LOCATIONS = [
    ('', 'Select a location...'),
    # Locations with actual data from the database
    ('Ahmedabad', 'Ahmedabad'),
    ('Amreli', 'Amreli'),
    ('Anand', 'Anand'),
    ('Banas Kantha', 'Banas Kantha'),
    ('Bharuch', 'Bharuch'),
    ('Bhavnagar', 'Bhavnagar'),
    ('Dahod', 'Dahod'),
    ('Dangs', 'Dangs'),
    ('Gandhinagar', 'Gandhinagar'),
    ('Jamnagar', 'Jamnagar'),
    ('Junagadh', 'Junagadh'),
    ('Kheda', 'Kheda'),
    ('Kutch', 'Kutch'),
    ('Mahesana', 'Mahesana'),
    ('Narmada', 'Narmada'),
    ('Navsari', 'Navsari'),
    ('Panchmahal', 'Panchmahal'),
    ('Patan', 'Patan'),
    ('Porbandar', 'Porbandar'),
    ('Rajkot', 'Rajkot'),
    ('Sabarkantha', 'Sabarkantha'),
    ('Surat', 'Surat'),
    ('Surendranagar', 'Surendranagar'),
    ('Tapi', 'Tapi'),
    ('Vadodara', 'Vadodara'),
    ('Valsad', 'Valsad'),
]

class CropForm(forms.Form):
    location = forms.ChoiceField(
        label='Location (District/City)', 
        choices=GUJARAT_LOCATIONS,
        widget=forms.Select(attrs={
            'class': 'form-control',
            'id': 'id_location'
        }),
        required=True
    )
    
    # Soil parameters (will be auto-filled but can be manually adjusted)
    N = forms.FloatField(
        label='Nitrogen (N)', 
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'readonly': 'readonly'})
    )
    P = forms.FloatField(
        label='Phosphorus (P)', 
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'readonly': 'readonly'})
    )
    K = forms.FloatField(
        label='Potassium (K)', 
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'readonly': 'readonly'})
    )
    ph = forms.FloatField(
        label='pH', 
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'readonly': 'readonly', 'step': '0.1'})
    )
    
    # Weather parameters (will be auto-filled)
    temperature = forms.FloatField(
        label='Temperature (°C)', 
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'readonly': 'readonly', 'step': '0.1'})
    )
    humidity = forms.FloatField(
        label='Humidity (%)', 
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'readonly': 'readonly', 'step': '0.1'})
    )
    rainfall = forms.FloatField(
        label='Rainfall (mm)', 
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'readonly': 'readonly', 'step': '0.1'})
    )
    
    def clean(self):
        cleaned_data = super().clean()
        # Ensure at least one set of parameters is provided
        if not any([cleaned_data.get('N'), cleaned_data.get('P'), cleaned_data.get('K'), 
                   cleaned_data.get('ph'), cleaned_data.get('temperature'), 
                   cleaned_data.get('humidity'), cleaned_data.get('rainfall')]):
            raise forms.ValidationError("Please enter a location to auto-fill parameters or manually enter values.")
        return cleaned_data
