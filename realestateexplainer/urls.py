from django.urls import path
from django.views.generic.base import RedirectView
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('simulator/', views.simulator, name='simulator'),
    
    # Definitions Hub
    path('definitions/', views.definitions, name='definitions'),
    
    # Main Topics
    path('definitions/titles/', views.titles, name='titles'),
    path('definitions/deeds/', views.deeds, name='deeds'),
    path('definitions/encumbrances/', views.encumbrances, name='encumbrances'),
    
    # I. ESTATES
    path('definitions/estates/', views.estates, name='estates'),
    path('definitions/estates/freehold/', views.freehold, name='freehold'),
    path('definitions/estates/freehold/estates-in-fee/', views.estates_in_fee, name='estates_in_fee'),
    path('definitions/estates/freehold/estates-in-fee/fee-simple-absolute/', views.fee_simple_absolute, name='fee_simple_absolute'),
    path('definitions/estates/freehold/estates-in-fee/fee-simple-defeasible/', views.fee_simple_defeasible, name='fee_simple_defeasible'),
    path('definitions/estates/freehold/estates-in-fee/fee-simple-defeasible/determinable/', views.determinable, name='determinable'),
    path('definitions/estates/freehold/estates-in-fee/fee-simple-defeasible/condition-subsequent/', views.condition_subsequent, name='condition_subsequent'),
    path('definitions/estates/freehold/estates-in-fee/fee-simple-defeasible/executory-limitation/', views.executory_limitation, name='executory_limitation'),
    path('definitions/estates/freehold/life-estate/', views.life_estate, name='life_estate'),
    path('definitions/estates/freehold/life-estate/rights-of-life-tenant/', views.rights_of_life_tenant, name='rights_of_life_tenant'),
    path('definitions/estates/freehold/life-estate/future-interests/', views.future_interests, name='future_interests'),
    path('definitions/estates/freehold/life-estate/future-interests/reversion/', views.reversion, name='reversion'),
    path('definitions/estates/freehold/life-estate/future-interests/remainder/', views.remainder, name='remainder'),
    path('definitions/estates/less-than-freehold/', views.less_than_freehold, name='less_than_freehold'),
    path('definitions/estates/less-than-freehold/estate-for-years/', views.estate_for_years, name='estate_for_years'),
    path('definitions/estates/less-than-freehold/period-to-period/', views.period_to_period, name='period_to_period'),
    path('definitions/estates/less-than-freehold/estate-at-will/', views.estate_at_will, name='estate_at_will'),
    path('definitions/estates/less-than-freehold/estate-at-sufferance/', views.estate_at_sufferance, name='estate_at_sufferance'),
    
    # II. ACQUISITIONS AND TRANSFERS
    path('definitions/Acquisitions-and-Transfers/', views.transfers, name='transfers'),
    path('definitions/Acquisitions-and-Transfers/by-deed/', views.by_deed, name='by_deed'),
    path('definitions/Acquisitions-and-Transfers/by-deed/key-parties/', views.deed_key_parties, name='deed_key_parties'),
    path('definitions/Acquisitions-and-Transfers/by-deed/types/', views.deed_types, name='deed_types'),
    path('definitions/Acquisitions-and-Transfers/by-deed/types/grant-deed/', views.grant_deed, name='grant_deed'),
    path('definitions/Acquisitions-and-Transfers/by-deed/types/quitclaim-deed/', views.quitclaim_deed, name='quitclaim_deed'),
    path('definitions/Acquisitions-and-Transfers/by-deed/types/subtypes/', views.deed_subtypes, name='deed_subtypes'),
    path('definitions/Acquisitions-and-Transfers/by-deed/valid-requirements/', views.deed_valid_requirements, name='deed_valid_requirements'),
    path('definitions/Acquisitions-and-Transfers/by-deed/delivery/', views.deed_delivery, name='deed_delivery'),
    path('definitions/Acquisitions-and-Transfers/by-will/', views.by_will, name='by_will'),
    path('definitions/Acquisitions-and-Transfers/by-will/types/', views.will_types, name='will_types'),
    path('definitions/Acquisitions-and-Transfers/by-will/types/witnessed/', views.witnessed_will, name='witnessed_will'),
    path('definitions/Acquisitions-and-Transfers/by-will/types/holographic/', views.holographic_will, name='holographic_will'),
    path('definitions/Acquisitions-and-Transfers/by-will/probate/', views.probate, name='will_probate'),
    path('definitions/Acquisitions-and-Transfers/revocable-living-trust/', views.revocable_living_trust, name='revocable_living_trust'),
    path('definitions/Acquisitions-and-Transfers/intestate-succession/', views.intestate_succession, name='intestate_succession'),
    path('definitions/Acquisitions-and-Transfers/accession/', views.accession, name='accession'),
    path('definitions/Acquisitions-and-Transfers/occupancy/', views.occupancy, name='occupancy'),
    path('definitions/Acquisitions-and-Transfers/occupancy/adverse-possession/', views.adverse_possession, name='adverse_possession'),
    path('definitions/Acquisitions-and-Transfers/occupancy/abandonment/', views.abandonment, name='abandonment'),
    path('definitions/Acquisitions-and-Transfers/occupancy/prescription/', views.prescription, name='prescription'),
    path('definitions/Acquisitions-and-Transfers/dedication/', views.dedication, name='dedication'),
    path('definitions/title/', views.title, name='title'),
    path('definitions/title/vesting/', views.vesting, name='vesting'),
    path('definitions/title/severalty/', views.severalty, name='severalty'),
    path('definitions/title/tenancy-in-common/', views.tenancy_in_common, name='tenancy_in_common'),
    path('definitions/title/joint-tenancy/', views.joint_tenancy, name='joint_tenancy'),
    path('definitions/title/tenancy-in-partnership/', views.tenancy_in_partnership, name='tenancy_in_partnership'),
    path('definitions/title/community-property/', views.community_property, name='community_property'),
    path('definitions/title/community-property-with-survivorship/', views.community_property_with_survivorship, name='community_property_with_survivorship'),
    
    # IV. RECORDING & ACKNOWLEDGMENT
    path('definitions/recording/', views.recording, name='recording'),
    path('definitions/recording/purpose/', views.recording_purpose, name='recording_purpose'),
    path('definitions/recording/priority/', views.recording_priority, name='recording_priority'),
    path('definitions/recording/exceptions/', views.recording_exceptions, name='recording_exceptions'),
    path('definitions/acknowledgment/', views.acknowledgment, name='acknowledgment'),
    path('definitions/acknowledgment/purpose/', views.acknowledgment_purpose, name='acknowledgment_purpose'),
    path('definitions/acknowledgment/notary-requirements/', views.notary_requirements, name='notary_requirements'),
    
    # Redirects from old /definitions/transfers/ paths to new /definitions/Acquisitions-and-Transfers/
    path('definitions/transfers/', RedirectView.as_view(url='/definitions/Acquisitions-and-Transfers/', permanent=True)),
    path('definitions/transfers/<path:rest>', RedirectView.as_view(url='/definitions/Acquisitions-and-Transfers/%(rest)s', permanent=True)),
]
