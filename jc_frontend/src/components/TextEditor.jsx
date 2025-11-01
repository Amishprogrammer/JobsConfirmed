import React, { useState, useEffect } from "react";
// import { CKEditor } from "@ckeditor/ckeditor5-react";
// import ClassicEditor from "@ckeditor/ckeditor5-build-classic";

export default function TextEditor({
  onChange,
  initialData,
  email,
  token,
  BACKEND_API_URL,
  role,
}) {
  // const [data, setData] = useState(initialData || "");

  // useEffect(() => {
  //   setData(initialData || "");
  // }, [initialData]);

  // function CustomUploadAdapterPlugin(editor) {
  //   editor.plugins.get("FileRepository").createUploadAdapter = (loader) => {
  //     return {
  //       upload: () =>
  //         loader.file.then(
  //           (file) =>
  //             new Promise((resolve, reject) => {
  //               const formData = new FormData();
  //               formData.append("file", file);
  //               fetch(`${BACKEND_API_URL}/api/files/upload-file`, {
  //                 headers: {
  //                   Authorization: `Bearer ${token}`,
  //                   Key: JSON.stringify({ email: email, role: role }),
  //                 },
  //                 method: "POST",
  //                 body: formData,
  //               })
  //                 .then((res) => res.json())
  //                 .then((res) => resolve({ default: res.url }))
  //                 .catch((err) => reject(err));
  //             })
  //         ),
  //       abort: () => {},
  //     };
  //   };
  // }

  return (
    <div>Text editor is currently disabled.</div>
    // <div
    //   style={{
    //     maxHeight: "90vh",
    //     overflowY: "auto",
    //     border: "1px solid #ccc",
    //     borderRadius: "5px",
    //     display: "flex",
    //     flexDirection: "column",
    //   }}
    // >
    //   <CKEditor
    //     editor={ClassicEditor}
    //     data={data}
    //     onChange={(event, editor) => {
    //       const content = editor.getData();
    //       setData(content);
    //       onChange?.(content);
    //     }}
    //     config={{
    //       extraPlugins: [CustomUploadAdapterPlugin],
    //       toolbar: {
    //         items: [
    //           "undo",
    //           "redo",
    //           "|",
    //           "heading",
    //           "|",
    //           "bold",
    //           "italic",
    //           "|",
    //           "bulletedList",
    //           "numberedList",
    //           "|",
    //           "link",
    //           "blockQuote",
    //           "imageUpload",
    //           "insertTable",
    //         ],
    //         shouldNotGroupWhenFull: true,
    //       },
    //       table: {
    //         contentToolbar: ["tableColumn", "tableRow", "mergeTableCells"],
    //       },
    //       placeholder: "Start editing...",
    //     }}
    //   />
    // </div>
  );
}
