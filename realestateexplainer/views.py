from django.shortcuts import render
from django.http import JsonResponse

def home(request):
    """Render the home page"""
    return render(request, 'index.html')

def simulator(request):
    """Render the ML simulator page"""
    return render(request, 'simulator.html')

# Definitions Hub
def definitions(request):
    """Render the main definitions page"""
    return render(request, 'definitions.html')

# Main Topics
def titles(request):
    """Render the titles page"""
    return render(request, 'titles.html')

def deeds(request):
    """Render the deeds page"""
    return render(request, 'deeds.html')

def encumbrances(request):
    """Render the encumbrances page"""
    return render(request, 'encumbrances.html')

# I. ESTATES
def estates(request):
    """Render the estates page"""
    return render(request, 'estates.html')

def freehold(request):
    """Render the freehold estates page"""
    return render(request, 'freehold.html')

def estates_in_fee(request):
    """Render the estates in fee page"""
    return render(request, 'estates-in-fee.html')

def fee_simple_absolute(request):
    """Render the fee simple absolute page"""
    return render(request, 'fee-simple-absolute.html')

def fee_simple_defeasible(request):
    """Render the fee simple defeasible page"""
    return render(request, 'fee-simple-defeasible.html')

def determinable(request):
    """Render the fee simple determinable page"""
    return render(request, 'determinable.html')

def condition_subsequent(request):
    """Render the fee simple subject to condition subsequent page"""
    return render(request, 'condition-subsequent.html')

def executory_limitation(request):
    """Render the fee simple subject to executory limitation page"""
    return render(request, 'executory-limitation.html')

def life_estate(request):
    """Render the life estate page"""
    return render(request, 'life-estate.html')

def rights_of_life_tenant(request):
    """Render the rights of life tenant page"""
    return render(request, 'rights-of-life-tenant.html')

def future_interests(request):
    """Render the future interests page"""
    return render(request, 'future-interests.html')

def reversion(request):
    """Render the reversion page"""
    return render(request, 'reversion.html')

def remainder(request):
    """Render the remainder page"""
    return render(request, 'remainder.html')

def less_than_freehold(request):
    """Render the less than freehold estates page"""
    return render(request, 'less-than-freehold.html')

def estate_for_years(request):
    """Render the estate for years page"""
    return render(request, 'estate-for-years.html')

def period_to_period(request):
    """Render the period to period page"""
    return render(request, 'period-to-period.html')

def estate_at_will(request):
    """Render the estate at will page"""
    return render(request, 'estate-at-will.html')

def estate_at_sufferance(request):
    """Render the estate at sufferance page"""
    return render(request, 'estate-at-sufferance.html')

# II. TRANSFERS
def transfers(request):
    """Render the acquisitions and transfers page"""
    return render(request, 'Acquisitions-and-Transfers.html')

def by_deed(request):
    """Render the transfers by deed page"""
    return render(request, 'by-deed.html')

def deed_key_parties(request):
    """Render the deed key parties page"""
    return render(request, 'deed-key-parties.html')

def deed_types(request):
    """Render the deed types page"""
    return render(request, 'deed-types.html')

def grant_deed(request):
    """Render the grant deed page"""
    return render(request, 'grant-deed.html')

def quitclaim_deed(request):
    """Render the quitclaim deed page"""
    return render(request, 'quitclaim-deed.html')

def deed_subtypes(request):
    """Render the deed subtypes page"""
    return render(request, 'deed-subtypes.html')

def deed_valid_requirements(request):
    """Render the deed valid requirements page"""
    return render(request, 'deed-valid-requirements.html')

def deed_delivery(request):
    """Render the deed delivery page"""
    return render(request, 'deed-delivery.html')

def by_will(request):
    """Render the transfers by will page"""
    return render(request, 'by-will.html')

def will_types(request):
    """Render the will types page"""
    return render(request, 'will-types.html')

def witnessed_will(request):
    """Render the witnessed will page"""
    return render(request, 'witnessed-will.html')

def holographic_will(request):
    """Render the holographic will page"""
    return render(request, 'holographic-will.html')

def probate(request):
    """Render the probate page"""
    return render(request, 'probate.html')

def revocable_living_trust(request):
    """Render the revocable living trust page"""
    return render(request, 'revocable-living-trust.html')

def intestate_succession(request):
    """Render the intestate succession page"""
    return render(request, 'intestate-succession.html')

# III. ACQUISITIONS
def acquisitions(request):
    """Render the acquisitions page"""
    return render(request, 'acquisitions.html')

def accession(request):
    """Render the accession page"""
    return render(request, 'accession.html')

def accretion(request):
    """Render the accretion page"""
    return render(request, 'accretion.html')

def alluvion(request):
    """Render the alluvion page"""
    return render(request, 'alluvion.html')

def avulsion(request):
    """Render the avulsion page"""
    return render(request, 'avulsion.html')

def occupancy(request):
    """Render the occupancy page"""
    return render(request, 'occupancy.html')

def adverse_possession(request):
    """Render the adverse possession page"""
    return render(request, 'adverse-possession.html')

def abandonment(request):
    """Render the abandonment page"""
    return render(request, 'abandonment.html')

def prescription(request):
    """Render the prescription page"""
    return render(request, 'prescription.html')

def dedication(request):
    """Render the dedication page"""
    return render(request, 'dedication.html')

# III. TITLE
def title(request):
    """Render the title page"""
    return render(request, 'title.html')

def vesting(request):
    """Render the vesting page"""
    return render(request, 'vesting.html')

def severalty(request):
    """Render the severalty page"""
    return render(request, 'severalty.html')

def tenancy_in_common(request):
    """Render the tenancy in common page"""
    return render(request, 'tenancy-in-common.html')

def joint_tenancy(request):
    """Render the joint tenancy page"""
    return render(request, 'joint-tenancy.html')

def tenancy_in_partnership(request):
    """Render the tenancy in partnership page"""
    return render(request, 'tenancy-in-partnership.html')

def community_property(request):
    """Render the community property page"""
    return render(request, 'community-property.html')

def community_property_with_survivorship(request):
    """Render the community property with survivorship page"""
    return render(request, 'community-property-with-survivorship.html')

# IV. RECORDING & ACKNOWLEDGMENT
def recording(request):
    """Render the recording page"""
    return render(request, 'recording.html')

def recording_purpose(request):
    """Render the recording purpose page"""
    return render(request, 'recording-purpose.html')

def recording_priority(request):
    """Render the recording priority page"""
    return render(request, 'recording-priority.html')

def recording_exceptions(request):
    """Render the recording exceptions page"""
    return render(request, 'recording-exceptions.html')

def acknowledgment(request):
    """Render the acknowledgment page"""
    return render(request, 'acknowledgment.html')

def acknowledgment_purpose(request):
    """Render the acknowledgment purpose page"""
    return render(request, 'acknowledgment-purpose.html')

def notary_requirements(request):
    """Render the notary requirements page"""
    return render(request, 'notary-requirements.html')

# API endpoints for future use with the ML model
def predict_value(request):
    """
    API endpoint that will integrate with ML model
    Takes property inputs and returns predicted value
    """
    if request.method == 'POST':
        # TODO: Integrate with trained ML model
        # For now, returns placeholder
        return JsonResponse({
            'predicted_value': 430000,
            'confidence': 0.85,
            'factors': {
                'property_condition': 15,
                'market_inventory': 25,
                'job_growth': 40,
                'neighborhood': 20
            }
        })
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)
