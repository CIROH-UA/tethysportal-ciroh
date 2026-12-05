"""ORCID sign-in backend that ORCID accepts."""

from social_core.backends.orcid import ORCIDOAuth2


class CirohORCIDOAuth2(ORCIDOAuth2):
    # ORCID matches redirect_uri exactly, so it rejects the random
    # ?redirect_state= the OAuth2 base adds. The state parameter still guards
    # the round trip, as it does for Google and GitHub. The name stays
    # "orcid": same callback URL and settings.
    REDIRECT_STATE = False
