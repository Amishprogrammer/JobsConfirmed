const JobClick = require("../models/JobClick");
const Student = require("../models/Student");
const College = require("../models/College");


exports.getViewedJobs = async (req, res) => {
    const { email } = req.params; 
    const { page = 1, limit = 10 } = req.query;

    const role = req.user.role;

    let userId = null;
    
    try {
        if (!email) {
            return res.status(400).json({ message: 'Email path parameter is missing.' });
        }

        if (role === "student") {
            const student = await Student.findOne({ 'email': email });
            userId = student ? student._id : null;
        } else if (role === "college") {
            const college = await College.findOne({ 'email': email });
            userId = college ? college._id : null;
        }

        if (!userId) {
            return res.status(404).json({ message: `User with email ${email} not found or role mismatch.` });
        }
        
        const pageNum = parseInt(page, 10) || 1;
        const limitNum = parseInt(limit, 10) || 10;
        const skip = (pageNum - 1) * limitNum;

        const history = await JobClick.find({ 
                [role === 'student' ? 'studentId' : 'collegeId']: userId 
            })
            .populate('jobId')
            .populate('jobAlertId')
            .sort({ clickedAt: -1 })
            .skip(skip)
            .limit(limitNum)
            .exec();

        const total = await JobClick.countDocuments({ 
             [role === 'student' ? 'studentId' : 'collegeId']: userId 
        });

        res.status(200).json({
            page: pageNum,
            totalRecords: total,
            viewedJobs: history,
            totalPages: Math.ceil(total / limitNum),
        });

    } catch (error) {
        console.error("Error fetching job history:", error);
        res.status(500).json({ message: 'Internal Server Error', error: error.message });
    }
};