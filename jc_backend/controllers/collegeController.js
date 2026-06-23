const { mongoose } = require("mongoose");
const College = require("../models/College");
const Student = require("../models/Student");
const User = require("../models/User");
const LoginHistory = require("../models/LoginHistory");
const CollegeHomeContent = require("../models/CollegeHomeContent");
const Permission = require("../models/Permission");
const bcrypt = require("bcryptjs");
const jwt = require("jsonwebtoken");
const sanitizeHtml = require("sanitize-html");
const { sendAccountVerificationEmail } = require("../service/emailService");
const { ensureSameCollege } = require("../middleware/ownership");

// Allowlist for CKEditor rich-text home content. Permits common formatting,
// links, images, tables, and inline style on span/div (font/color), while
// stripping scripts, styles, iframes/objects/embeds, on* handlers, and
// javascript: URLs to block stored XSS at the source.
const HOME_CONTENT_SANITIZE_CONFIG = {
  allowedTags: [
    "h1", "h2", "h3", "h4", "h5", "h6",
    "p", "br", "hr", "span", "div",
    "strong", "b", "em", "i", "u", "s", "strike", "sub", "sup",
    "ul", "ol", "li",
    "a", "img",
    "blockquote", "pre", "code",
    "table", "thead", "tbody", "tfoot", "tr", "th", "td", "caption", "colgroup", "col",
    "figure", "figcaption",
  ],
  allowedAttributes: {
    a: ["href", "name", "target", "rel", "title"],
    img: ["src", "alt", "title", "width", "height"],
    span: ["style", "class"],
    div: ["style", "class"],
    p: ["style", "class"],
    td: ["style", "class", "colspan", "rowspan"],
    th: ["style", "class", "colspan", "rowspan"],
    table: ["style", "class", "border", "cellpadding", "cellspacing"],
    col: ["style", "span", "width"],
    figure: ["style", "class"],
    "*": ["style", "class"],
  },
  // Restrict which CSS properties may appear in style attributes.
  allowedStyles: {
    "*": {
      color: [/.*/],
      "background-color": [/.*/],
      "font-size": [/.*/],
      "font-family": [/.*/],
      "font-weight": [/.*/],
      "font-style": [/.*/],
      "text-align": [/.*/],
      "text-decoration": [/.*/],
      "line-height": [/.*/],
      width: [/.*/],
      height: [/.*/],
      "border-color": [/.*/],
      "border-width": [/.*/],
      "border-style": [/.*/],
    },
  },
  allowedSchemes: ["http", "https", "mailto", "tel"],
  allowedSchemesByTag: {
    img: ["http", "https", "data"],
  },
  // Force safe rel on links that open new tabs; drop unknown/empty tags.
  transformTags: {
    a: sanitizeHtml.simpleTransform("a", { rel: "noopener noreferrer" }, true),
  },
  disallowedTagsMode: "discard",
};

exports.getCollegeNames = async (req, res) => {
  try {
    const colleges = await College.find().select("name");
    res.json(colleges);
  } catch (err) {
    res.status(500).json({ error: "Failed to fetch colleges" });
  }
};

exports.registerCollege = async (req, res) => {
  try {
    const {
      name,
      college_website,
      address_line1,
      address_line2,
      city,
      state,
      zip_code,
      country,
      email,
      contact,
      poc_name,
      poc_number,
      range_of_number_of_students,
      password,
    } = req.body;

    if (!name || !email || !password) {
      return res
        .status(400)
        .json({ message: "Name, email, and password are required" });
    }

    // Check if email already exists
    const existing = await User.findOne({ email });
    if (existing) {
      return res
        .status(400)
        .json({ message: "College already registered with this email." });
    }
    
    // Create College entry
    const college = new College({
      name,
      college_website,
      address_line1,
      address_line2,
      city,
      state,
      zip_code,
      country,
      contact,
      poc_name,
      poc_number,
      student_limit: parseInt(range_of_number_of_students),
      keyword_limit: 25,
    });

    await college.save();
    
    // Hash password
    const decodedPassword = Buffer.from(password, 'base64').toString('utf-8');
    const hashedPassword = await bcrypt.hash(decodedPassword, 10);

    // Create Permission entries for the college
    const basicPermissions = await Permission.find({ role: { $in: ["college", "all"] }, type: { $in: ["basic", "addon"] } });
    const permissionKeys = basicPermissions.map(perm => perm.key);
    const token = jwt.sign({ email: email, college_id: college._id }, process.env.JWT_SECRET, { expiresIn: "7d" })
    // Create User entry
    const user = new User({
      name,
      email,
      password: hashedPassword,
      role: "college",
      college: college._id,
      permissions: permissionKeys,
      token: token,
    });
    await user.save();

    const collegeHomeContent = new CollegeHomeContent({
      college: college._id,
      content: `<h3>Workspace of <strong>${name}</strong></h3>`,
    });
    await collegeHomeContent.save();

    // Don’t return the password in response
    const safeCollege = college.toObject();
    delete safeCollege.password;

    const url = `${process.env.FRONTEND_URI}/verify-account?token=${token}`;
    await sendAccountVerificationEmail(email, name, url);

    res.status(201).json({
      message: "College registered successfully, please verify your email",
      college: safeCollege,
    });
  } catch (error) {
    res
      .status(500)
      .json({ message: "Error registering college", error: error.message });
  }
};

exports.getHomeContent = async (req, res) => {
  try {
    const { college_id } = req.params;
    if (!ensureSameCollege(req, college_id)) {
      return res.status(403).json({ message: "Forbidden" });
    }
    const homeContent = await CollegeHomeContent.findOne({
      college: new mongoose.Types.ObjectId(college_id),
    });
    res.json({ content: homeContent ? homeContent.content : "" });
  } catch (error) {
    console.error("Error fetching home content:", error.message);
    res
      .status(500)
      .json({ message: "Error fetching home content", error: error.message });
  }
};

exports.saveHomeContent = async (req, res) => {
  try {
    const { college_id } = req.params;
    const { content } = req.body;

    const role = req.user.role;
    if (role !== "college") {
      return res.status(403).json({ message: "Not authorized to access this resource" });
    }
    if (!ensureSameCollege(req, college_id)) {
      return res.status(403).json({ message: "Forbidden" });
    }

    // Sanitize rich-text HTML before persisting to prevent stored XSS, since
    // this content is later rendered via dangerouslySetInnerHTML on the client.
    const safeContent = sanitizeHtml(content || "", HOME_CONTENT_SANITIZE_CONFIG);

    const homeContent = await CollegeHomeContent.findOneAndUpdate(
      { college: new mongoose.Types.ObjectId(college_id) },
      { content: safeContent },
      { new: true, upsert: true }
    );

    res.json({ message: "Home content updated successfully" });
  } catch (error) {
    console.error("Error saving home content:", error.message);
    res
      .status(500)
      .json({ message: "Error saving home content", error: error.message });
  }
};
