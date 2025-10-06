const Company = require('../models/Company');
const Profile = require('../models/Profile');

exports.searchCompanies = async (req, res) => {
    try {
        const { term } = req.query;
        if (!term) {
            return res.status(400).json({ message: 'Query parameter is required' });
        }

        const companies = await Company.find(
            { company_name: { $regex: term, $options: 'i' } },
        ).limit(5);

        res.status(200).json(companies);
    } catch (error) {
        console.error("Error searching companies:", error);
        res.status(500).json({ message: 'Internal server error' });
    }
};

exports.getReferralsByCompany = async (req, res) => {
    try {
        const { companyId } = req.params;
        const { page = 1, limit = 10 } = req.query;

        const referrals = await Profile.find({ company: companyId })
            .skip((page - 1) * limit)
            .limit(limit);

        res.status(200).json(referrals);
    } catch (error) {
        console.error("Error fetching referrals:", error);
        res.status(500).json({ message: 'Internal server error' });
    }
};