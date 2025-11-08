const { mongoose } = require("mongoose");
const Permission = require("../models/Permission");

exports.getPermissions = async (req, res) => {
  try {
    let {role_type, permission_type} = req.query;
    if(permission_type === 'all'){
        permission_type = ["basic", "addon"];
    }
    else{
        permission_type = [permission_type];
    }
    const permissions = await Permission.find({ role: {"$in": [role_type, "all"]}, type: {"$in": permission_type}});
    res.json({ permissions });
  } catch (error) {
    res.status(500).json({ message: "Error fetching permissions", error: error.message });
  }
};
