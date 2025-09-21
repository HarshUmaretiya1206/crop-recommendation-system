$(document).ready(function () {
    // Auto-fill data when location dropdown changes
    $('#id_location').on('change', function () {
        var location = $(this).val();
        console.log('Location selected:', location);
        if (location && location !== '') {
            // Show loading indicator
            document.getElementById('loading').style.display = 'block';
            console.log('Starting data fetch for:', location);
            
            // Fetch location data using the existing API
            fetch('/api/fetch-location-data/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value
                },
                body: JSON.stringify({ location: location })
            })
            .then(response => {
                if (!response.ok) {
                    throw new Error('Network response was not ok: ' + response.status);
                }
                return response.json();
            })
            .then(data => {
                console.log('API Response received:', data);
                document.getElementById('loading').style.display = 'none';
                
                if (data.error) {
                    console.error('API Error:', data.error);
                    showNotification('Error: ' + data.error, 'error');
                    return;
                }

                // Fill form with fetched data
                if (data.weather) {
                    document.getElementById('id_temperature').value = data.weather.temperature || '';
                    document.getElementById('id_humidity').value = data.weather.humidity || '';
                    document.getElementById('id_rainfall').value = data.weather.rainfall || '';
                }

                if (data.soil) {
                    document.getElementById('id_N').value = data.soil.N || '';
                    document.getElementById('id_P').value = data.soil.P || '';
                    document.getElementById('id_K').value = data.soil.K || '';
                    document.getElementById('id_ph').value = data.soil.ph || '';
                }

                // Show location information
                showLocationInfo(location, data);
                
                // Show success message
                showNotification('Data fetched successfully for ' + location + '!', 'success');
            })
            .catch(error => {
                document.getElementById('loading').style.display = 'none';
                console.error('Error:', error);
                showNotification('Error fetching data. Please try again.', 'error');
            });
        }
    });
    
    // Show location information
    function showLocationInfo(location, data) {
        // Location region mapping
        var locationRegions = {
            'ahmedabad': 'North Gujarat', 'gandhinagar': 'North Gujarat', 'mahesana': 'North Gujarat',
            'patan': 'North Gujarat', 'banas kantha': 'North Gujarat', 'sabarkantha': 'North Gujarat',
            'rajkot': 'Saurashtra', 'jamnagar': 'Saurashtra', 'bhavnagar': 'Saurashtra',
            'amreli': 'Saurashtra', 'junagadh': 'Saurashtra', 'porbandar': 'Saurashtra',
            'surendranagar': 'Saurashtra', 'kutch': 'Saurashtra',
            'surat': 'South Gujarat', 'valsad': 'South Gujarat', 'navsari': 'South Gujarat',
            'bharuch': 'South Gujarat', 'narmada': 'South Gujarat', 'tapi': 'South Gujarat',
            'dangs': 'South Gujarat',
            'vadodara': 'Central Gujarat', 'anand': 'Central Gujarat', 'kheda': 'Central Gujarat',
            'panchmahal': 'Central Gujarat', 'dahod': 'Central Gujarat'
        };
        
        var region = locationRegions[location.toLowerCase()] || 'Gujarat';
        var soilType = data.soil ? data.soil.soil_type : 'Mixed soil';
        var climate = data.weather ? data.weather.description : 'Temperate';
        var rainfall = data.weather ? data.weather.rainfall + ' mm' : 'Variable';
        
        // Update location info display
        document.getElementById('selected-location-name').textContent = location;
        document.getElementById('location-region').textContent = region;
        document.getElementById('location-soil').textContent = soilType;
        document.getElementById('location-climate').textContent = climate;
        document.getElementById('location-rainfall').textContent = rainfall;
        
        // Show the location info
        document.getElementById('location-info').style.display = 'block';
    }
    
    // Notification function
    function showNotification(message, type) {
        console.log('Showing notification:', message, type);
        var alertClass = type === 'success' ? 'alert-success' : 'alert-danger';
        var notification = $('<div class="alert ' + alertClass + ' alert-dismissible fade show" role="alert">' +
            message +
            '<button type="button" class="close" data-dismiss="alert" aria-label="Close">' +
            '<span aria-hidden="true">&times;</span>' +
            '</button>' +
            '</div>');
        
        // Insert notification at the top of the form
        $('#cropForm').prepend(notification);
        
        // Auto-dismiss after 5 seconds
        setTimeout(function() {
            notification.alert('close');
        }, 5000);
    }
});
