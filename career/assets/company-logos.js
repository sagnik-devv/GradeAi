/**
 * Centralized Company Logo Resolver for GradeWise AI Career Hub
 * Guarantees authentic, vector/high-res brand assets across all pages.
 * Never degrades to text initials or generic placeholder letters.
 */
(function(window) {
    'use strict';

    // Canonical mapping from normalized company keys to local asset paths
    // Paths are relative to career/ pages
    const LOGO_MAP = {
        'google': 'assets/companies/google.svg',
        'microsoft': 'assets/companies/microsoft.svg',
        'amazon': 'assets/companies/amazon.svg',
        'adobe': 'assets/companies/adobe.svg',
        'deloitte': 'assets/companies/deloitte.svg',
        'accenture': 'assets/companies/accenture.svg',
        'tcs': 'assets/companies/tcs.svg',
        'tata consultancy services': 'assets/companies/tcs.svg',
        'tata consultancy services (tcs)': 'assets/companies/tcs.svg',
        'infosys': 'assets/companies/infosys.svg',
        'cognizant': 'assets/companies/cognizant.svg',
        'wipro': 'assets/companies/wipro.svg',
        'capgemini': 'assets/companies/capgemini.svg',
        'oracle': 'assets/companies/oracle.svg',
        'ibm': 'assets/companies/ibm.svg',
        'jpmorgan': 'assets/companies/jpmorgan.svg',
        'jpmorgan chase': 'assets/companies/jpmorgan.svg',
        'jp morgan': 'assets/companies/jpmorgan.svg',
        'goldman': 'assets/companies/goldman.svg',
        'goldman sachs': 'assets/companies/goldman.svg',
        'atlassian': 'assets/companies/atlassian.svg',
        'cisco': 'assets/companies/cisco.svg',
        'cisco systems': 'assets/companies/cisco.svg',
        'uber': 'assets/companies/uber.png',
        'swiggy': 'assets/companies/swiggy.svg',
        'zomato': 'assets/companies/zomato.png',
        'razorpay': 'assets/companies/razorpay.svg',
        'phonepe': 'assets/companies/phonepe.svg',
        'groww': 'assets/companies/groww.svg',
        'crowdstrike': 'assets/companies/crowdstrike.svg'
    };

    const DEFAULT_LOGO = 'assets/companies/default.svg';

    /**
     * Resolves an authentic, official company logo URL
     * @param {string} companyName - Name or identifier of the company
     * @param {string} [providedUrl] - Optional URL provided in data
     * @returns {string} - Local SVG/PNG URL or clean corporate badge fallback
     */
    function getCompanyLogo(companyName, providedUrl) {
        if (!companyName) return DEFAULT_LOGO;
        const norm = String(companyName).toLowerCase().trim();

        // 1. Direct match
        if (LOGO_MAP[norm]) {
            return LOGO_MAP[norm];
        }

        // 2. Keyword/substring match
        for (const [key, path] of Object.entries(LOGO_MAP)) {
            if (norm.includes(key)) {
                return path;
            }
        }

        // 3. Check if provided URL is a valid local or non-blocked asset
        if (providedUrl && typeof providedUrl === 'string') {
            const trimmed = providedUrl.trim();
            if (trimmed && !trimmed.includes('ui-avatars.com') && !trimmed.includes('upload.wikimedia.org')) {
                return trimmed;
            }
        }

        // 4. Default clean vector building badge
        return DEFAULT_LOGO;
    }

    // Expose globally
    window.getCompanyLogo = getCompanyLogo;
    window.DEFAULT_COMPANY_LOGO = DEFAULT_LOGO;

})(window);
