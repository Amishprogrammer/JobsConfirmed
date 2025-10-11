import React, { useState, useEffect } from "react";
import { CKEditor } from "@ckeditor/ckeditor5-react";
import ClassicEditor from "@ckeditor/ckeditor5-build-classic";

export default function TextEditor({ onChange, initialData, email, token, BACKEND_API_URL, role }) {
  const [data, setData] = useState(initialData || "");

  // Update editor if initialData changes
  useEffect(() => {
    setData(initialData || "");
  }, [initialData]);

  function CustomUploadAdapterPlugin(editor) {
    editor.plugins.get("FileRepository").createUploadAdapter = (loader) => {
      return {
        upload: () =>
          loader.file.then(
            (file) =>
              new Promise((resolve, reject) => {
                const formData = new FormData();
                formData.append("file", file);
                fetch(`${BACKEND_API_URL}/api/images/upload-image`, {
                    headers: {
                      Authorization: `Bearer ${token}`,
                      Key: JSON.stringify({ email: email, role: role }),
                    },
                  method: "POST",
                  body: formData,
                })
                  .then((res) => res.json())
                  .then((res) => resolve({ default: res.url }))
                  .catch((err) => reject(err));
              })
          ),
        abort: () => {},
      };
    };
  }

  return (
    <CKEditor
      editor={ClassicEditor}
      data={data}
      onChange={(event, editor) => {
        const content = editor.getData();
        setData(content);
        onChange?.(content);
      }}
      config={{
        extraPlugins: [CustomUploadAdapterPlugin],
        toolbar: [
          "heading",
          "|",
          "bold",
          "italic",
          "link",
          "bulletedList",
          "numberedList",
          "blockQuote",
          "imageUpload",
          "|",
          "undo",
          "redo",
        ],
        placeholder: "Start editing...",
      }}
    />
  );
}
