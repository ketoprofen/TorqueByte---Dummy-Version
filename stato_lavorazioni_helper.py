from datetime import datetime, timedelta

def calculate_working_days(start_date, end_date):
    """
    Returns the count of weekdays between two dates.
    
    Args:
        start_date: A datetime.date object for the start date
        end_date: A datetime.date object for the end date
        
    Returns:
        int: The number of working days (excluding weekends) between the dates.
             Always returns at least 1 if dates are valid.
    """
    # Calculate days between the dates (including the start date)
    if start_date == end_date:
        return 1
        
    # Ensure we're counting from earlier date to later date
    earlier_date = min(start_date, end_date)
    later_date = max(start_date, end_date)
    
    total_days = (later_date - earlier_date).days + 1
    day_gen = (earlier_date + timedelta(days=x) for x in range(total_days))
    days = sum(1 for d in day_gen if d.weekday() < 5)
    
    # Ensure we never return 0, always at least 1
    return max(1, days)

def format_targa_with_days(targa, data_entrata, today_date=None):
    """
    Formats a targa with the number of working days since entrata date.
    
    Args:
        targa: The vehicle license plate
        data_entrata: The entry date string in format 'dd/mm/yyyy'
        today_date: Current date for calculation (defaults to today if None)
        
    Returns:
        str: Formatted string with targa and days, or just targa if no entry date
    """
    if not data_entrata:
        return targa
        
    try:
        if today_date is None:
            today_date = datetime.now().date()
            
        entrata_date = datetime.strptime(data_entrata, '%d/%m/%Y').date()
        days = calculate_working_days(entrata_date, today_date)
        
        return f"{targa} - {days} GG"
    except (ValueError, TypeError):
        # If there's an error parsing the date, just return the targa
        return targa

def format_targa_with_perizia_days(targa, data_attesa_perizia, today_date=None):
    """
    Formats a targa with the number of working days since attesa perizia date for Attesa Perizia column.
    
    Args:
        targa: The vehicle license plate
        data_attesa_perizia: The attesa perizia date string in format 'dd/mm/yyyy'
        today_date: Current date for calculation (defaults to today if None)
        
    Returns:
        str: Formatted string with targa and days, or just targa if no attesa perizia date
    """
    if not data_attesa_perizia:
        return targa  # Return just targa instead of None
        
    try:
        if today_date is None:
            today_date = datetime.now().date()
            
        perizia_date = datetime.strptime(data_attesa_perizia, '%d/%m/%Y').date()
        days = calculate_working_days(perizia_date, today_date)
        
        return f"{targa} - {days} GG"
    except (ValueError, TypeError):
        # If there's an error parsing the date, just return the targa
        return targa

def format_targa_with_autorizzazione_days(targa, data_attesa_autorizzazione, today_date=None):
    """
    Formats a targa with the number of working days since autorizzazione date for Attesa Autorizzazione column.
    
    Args:
        targa: The vehicle license plate
        data_attesa_autorizzazione: The autorizzazione date string in format 'dd/mm/yyyy'
        today_date: Current date for calculation (defaults to today if None)
        
    Returns:
        str: Formatted string with targa and days, or just targa if no autorizzazione date
    """
    if not data_attesa_autorizzazione:
        return targa
        
    try:
        if today_date is None:
            today_date = datetime.now().date()
            
        autorizzazione_date = datetime.strptime(data_attesa_autorizzazione, '%d/%m/%Y').date()
        days = calculate_working_days(autorizzazione_date, today_date)
        
        return f"{targa} - {days} GG"
    except (ValueError, TypeError):
        # If there's an error parsing the date, just return the targa
        return targa

def format_targa_with_ricambi_days(targa, attesa_ricambi_first, today_date=None):
    """
    Formats a targa with the number of working days since ricambi date for Attesa Ricambi column.
    
    Args:
        targa: The vehicle license plate
        attesa_ricambi_first: The date when parts were first requested in format 'dd/mm/yyyy'
        today_date: Current date for calculation (defaults to today if None)
        
    Returns:
        str: Formatted string with targa and days, or just targa if no ricambi date
    """
    if not attesa_ricambi_first:
        return targa
        
    try:
        if today_date is None:
            today_date = datetime.now().date()
            
        ricambi_date = datetime.strptime(attesa_ricambi_first, '%d/%m/%Y').date()
        days = calculate_working_days(ricambi_date, today_date)
        
        return f"{targa} - {days} GG"
    except (ValueError, TypeError):
        # If there's an error parsing the date, just return the targa
        return targa

def format_targa_with_iniziare_carr_days(targa, data_iniziare_carr, today_date=None):
    """
    Formats a targa with the number of working days since iniziare carr date for Iniziare Carr column.
    
    Args:
        targa: The vehicle license plate
        data_iniziare_carr: The date when the vehicle was set to start carrozzeria work in format 'dd/mm/yyyy'
        today_date: Current date for calculation (defaults to today if None)
        
    Returns:
        str: Formatted string with targa and days, or just targa if no iniziare carr date
    """
    if not data_iniziare_carr:
        return targa
        
    try:
        if today_date is None:
            today_date = datetime.now().date()
            
        iniziare_carr_date = datetime.strptime(data_iniziare_carr, '%d/%m/%Y').date()
        days = calculate_working_days(iniziare_carr_date, today_date)
        
        return f"{targa} - {days} GG"
    except (ValueError, TypeError):
        # If there's an error parsing the date, just return the targa
        return targa

def format_targa_with_iniziare_mecc_days(targa, data_iniziare_mecc, today_date=None):
    """
    Formats a targa with the number of working days since iniziare mecc date for Iniziare Mecc column.
    
    Args:
        targa: The vehicle license plate
        data_iniziare_mecc: The date when the vehicle was set to start mechanical work in format 'dd/mm/yyyy'
        today_date: Current date for calculation (defaults to today if None)
        
    Returns:
        str: Formatted string with targa and days, or just targa if no iniziare mecc date
    """
    if not data_iniziare_mecc:
        return targa
        
    try:
        if today_date is None:
            today_date = datetime.now().date()
            
        iniziare_mecc_date = datetime.strptime(data_iniziare_mecc, '%d/%m/%Y').date()
        days = calculate_working_days(iniziare_mecc_date, today_date)
        
        return f"{targa} - {days} GG"
    except (ValueError, TypeError):
        # If there's an error parsing the date, just return the targa
        return targa

def format_targa_with_casa_madre_days(targa, data_casa_madre, today_date=None):
    """
    Formats a targa with the number of working days since casa madre date for In Casa Madre column.
    
    Args:
        targa: The vehicle license plate
        data_casa_madre: The date when the vehicle was sent to casa madre in format 'dd/mm/yyyy'
        today_date: Current date for calculation (defaults to today if None)
        
    Returns:
        str: Formatted string with targa and days, or just targa if no casa madre date
    """
    if not data_casa_madre:
        return targa
        
    try:
        if today_date is None:
            today_date = datetime.now().date()
            
        casa_madre_date = datetime.strptime(data_casa_madre, '%d/%m/%Y').date()
        days = calculate_working_days(casa_madre_date, today_date)
        
        return f"{targa} - {days} GG"
    except (ValueError, TypeError):
        # If there's an error parsing the date, just return the targa
        return targa

def format_targa_with_collaudo_carr_days(targa, data_collaudo_carr, today_date=None):
    """
    Formats a targa with the number of working days since collaudo carr date for Collaudo Carr column.
    
    Args:
        targa: The vehicle license plate
        data_collaudo_carr: The date when the vehicle was set for carrozzeria inspection in format 'dd/mm/yyyy'
        today_date: Current date for calculation (defaults to today if None)
        
    Returns:
        str: Formatted string with targa and days, or just targa if no collaudo carr date
    """
    if not data_collaudo_carr:
        return targa
        
    try:
        if today_date is None:
            today_date = datetime.now().date()
            
        collaudo_carr_date = datetime.strptime(data_collaudo_carr, '%d/%m/%Y').date()
        days = calculate_working_days(collaudo_carr_date, today_date)
        
        return f"{targa} - {days} GG"
    except (ValueError, TypeError):
        # If there's an error parsing the date, just return the targa
        return targa

def format_targa_with_collaudo_mecc_days(targa, data_collaudo_mecc, today_date=None):
    """
    Formats a targa with the number of working days since collaudo mecc date for Collaudo Mecc column.
    
    Args:
        targa: The vehicle license plate
        data_collaudo_mecc: The date when the vehicle was set for mechanical inspection in format 'dd/mm/yyyy'
        today_date: Current date for calculation (defaults to today if None)
        
    Returns:
        str: Formatted string with targa and days, or just targa if no collaudo mecc date
    """
    if not data_collaudo_mecc:
        return targa
        
    try:
        if today_date is None:
            today_date = datetime.now().date()
            
        collaudo_mecc_date = datetime.strptime(data_collaudo_mecc, '%d/%m/%Y').date()
        days = calculate_working_days(collaudo_mecc_date, today_date)
        
        return f"{targa} - {days} GG"
    except (ValueError, TypeError):
        # If there's an error parsing the date, just return the targa
        return targa

def format_targa_with_lavaggio_days(targa, data_lavaggio, today_date=None):
    """
    Formats a targa with the number of working days since lavaggio date for Lavaggio column.
    
    Args:
        targa: The vehicle license plate
        data_lavaggio: The date when the vehicle was set for washing in format 'dd/mm/yyyy'
        today_date: Current date for calculation (defaults to today if None)
        
    Returns:
        str: Formatted string with targa and days, or just targa if no lavaggio date
    """
    if not data_lavaggio:
        return targa
        
    try:
        if today_date is None:
            today_date = datetime.now().date()
            
        lavaggio_date = datetime.strptime(data_lavaggio, '%d/%m/%Y').date()
        days = calculate_working_days(lavaggio_date, today_date)
        
        return f"{targa} - {days} GG"
    except (ValueError, TypeError):
        # If there's an error parsing the date, just return the targa
        return targa

def format_targa_with_controllo_finale_days(targa, data_controllo_finale, today_date=None):
    """
    Formats a targa with the number of working days since controllo finale date for Controllo Finale column.
    
    Args:
        targa: The vehicle license plate
        data_controllo_finale: The date when the vehicle was set for final inspection in format 'dd/mm/yyyy'
        today_date: Current date for calculation (defaults to today if None)
        
    Returns:
        str: Formatted string with targa and days, or just targa if no controllo finale date
    """
    if not data_controllo_finale:
        return targa
        
    try:
        if today_date is None:
            today_date = datetime.now().date()
            
        controllo_finale_date = datetime.strptime(data_controllo_finale, '%d/%m/%Y').date()
        days = calculate_working_days(controllo_finale_date, today_date)
        
        return f"{targa} - {days} GG"
    except (ValueError, TypeError):
        # If there's an error parsing the date, just return the targa
        return targa

def format_targa_with_photoshooting_days(targa, data_photoshooting, today_date=None):
    """
    Formats a targa with the number of working days since photoshooting date for Photoshooting column.
    
    Args:
        targa: The vehicle license plate
        data_photoshooting: The date when the vehicle was set for photoshooting in format 'dd/mm/yyyy'
        today_date: Current date for calculation (defaults to today if None)
        
    Returns:
        str: Formatted string with targa and days, or just targa if no photoshooting date
    """
    if not data_photoshooting:
        return targa
        
    try:
        if today_date is None:
            today_date = datetime.now().date()
            
        photoshooting_date = datetime.strptime(data_photoshooting, '%d/%m/%Y').date()
        days = calculate_working_days(photoshooting_date, today_date)
        
        return f"{targa} - {days} GG"
    except (ValueError, TypeError):
        # If there's an error parsing the date, just return the targa
        return targa

def format_targa_with_altri_lavori_days(targa, data_altri_lavori, today_date=None):
    """
    Formats a targa with the number of working days since altri lavori date for Altri Lavori column.
    
    Args:
        targa: The vehicle license plate
        data_altri_lavori: The date when the vehicle was set for other works in format 'dd/mm/yyyy'
        today_date: Current date for calculation (defaults to today if None)
        
    Returns:
        str: Formatted string with targa and days, or just targa if no altri lavori date
    """
    if not data_altri_lavori:
        return targa
        
    try:
        if today_date is None:
            today_date = datetime.now().date()
            
        altri_lavori_date = datetime.strptime(data_altri_lavori, '%d/%m/%Y').date()
        days = calculate_working_days(altri_lavori_date, today_date)
        
        return f"{targa} - {days} GG"
    except (ValueError, TypeError):
        # If there's an error parsing the date, just return the targa
        return targa

def format_targa_with_gestione_altri_reparti_days(targa, data_gestione_altri_reparti, today_date=None):
    """
    Formats a targa with the number of working days since gestione altri reparti date for Gestione Altri Reparti column.
    
    Args:
        targa: The vehicle license plate
        data_gestione_altri_reparti: The gestione altri reparti date string in format 'dd/mm/yyyy'
        today_date: Current date for calculation (defaults to today if None)
        
    Returns:
        str: Formatted string with targa and days, or just targa if no gestione altri reparti date
    """
    if not data_gestione_altri_reparti:
        return targa
        
    try:
        if today_date is None:
            today_date = datetime.now().date()
            
        gestione_date = datetime.strptime(data_gestione_altri_reparti, '%d/%m/%Y').date()
        days = calculate_working_days(gestione_date, today_date)
        
        return f"{targa} - {days} GG"
    except (ValueError, TypeError):
        # If there's an error parsing the date, just return the targa
        return targa