package org.bggremlingroup.ttvcompanion;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.graphics.Color;
import android.net.Uri;
import android.net.http.SslError;
import android.os.Bundle;
import android.view.View;
import android.view.WindowInsets;
import android.webkit.ClientCertRequest;
import android.webkit.CookieManager;
import android.webkit.GeolocationPermissions;
import android.webkit.PermissionRequest;
import android.webkit.SslErrorHandler;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;
import java.io.ByteArrayInputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.ArrayList;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** A restricted client. There is no native JavaScript bridge or phone server. */
public final class MainActivity extends Activity {
    private static final int PICK_FILE = 41, SAVE_FILE = 42;
    private WebView web;
    private EditText address;
    private String pairedHost = "", pendingDownload = "";
    private ValueCallback<Uri[]> upload;
    private final ExecutorService downloads = Executors.newSingleThreadExecutor();

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(12, 12, 12, 8);
        root.setBackgroundColor(Color.rgb(18, 14, 27));
        root.setOnApplyWindowInsetsListener((view, insets) -> {
            view.setPadding(12+insets.getSystemWindowInsetLeft(), 12+insets.getSystemWindowInsetTop(),
                    12+insets.getSystemWindowInsetRight(), 8+insets.getSystemWindowInsetBottom());
            return insets;
        });
        TextView title = new TextView(this);
        title.setText("TTV Companion · your own PC"); title.setTextSize(19); title.setTextColor(Color.WHITE);
        root.addView(title);
        address = new EditText(this);
        address.setSingleLine(true); address.setTextColor(Color.WHITE);
        address.setHintTextColor(Color.LTGRAY);
        address.setHint("https://your-pc.your-tailnet.ts.net");
        address.setInputType(android.text.InputType.TYPE_CLASS_TEXT | android.text.InputType.TYPE_TEXT_VARIATION_URI);
        address.setText(getPreferences(MODE_PRIVATE).getString("server", ""));
        root.addView(address);
        LinearLayout buttons = new LinearLayout(this);
        Button connect = new Button(this); connect.setText("Connect"); connect.setOnClickListener(v -> connect());
        Button disconnect = new Button(this); disconnect.setText("Disconnect");
        disconnect.setOnClickListener(v -> { web.stopLoading(); web.loadUrl("about:blank");
            CookieManager.getInstance().removeAllCookies(null); pairedHost=""; });
        Button help = new Button(this); help.setText("Pairing"); help.setOnClickListener(v -> pairing());
        buttons.addView(connect); buttons.addView(disconnect); buttons.addView(help); root.addView(buttons);
        web = new WebView(this);
        WebView.setWebContentsDebuggingEnabled(false);
        WebSettings settings = web.getSettings();
        settings.setJavaScriptEnabled(true); settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(false);
        // Selected content:// URIs are granted individually by Android's picker.
        settings.setAllowContentAccess(true);
        settings.setAllowFileAccessFromFileURLs(false); settings.setAllowUniversalAccessFromFileURLs(false);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        settings.setJavaScriptCanOpenWindowsAutomatically(false); settings.setSupportMultipleWindows(false);
        settings.setGeolocationEnabled(false); settings.setSafeBrowsingEnabled(true);
        settings.setMediaPlaybackRequiresUserGesture(true); settings.setSaveFormData(false);
        settings.setUserAgentString(settings.getUserAgentString()+" TTVCompanion/1.0");
        CookieManager.getInstance().setAcceptThirdPartyCookies(web, false);
        web.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                if (allowed(request.getUrl())) return false;
                Uri uri = request.getUrl();
                String host=uri.getHost();
                if (request.isForMainFrame() && request.hasGesture() && "https".equals(uri.getScheme())
                        && host!=null && (host.equals("perchance.org") || host.endsWith(".perchance.org"))) {
                    try { startActivity(new Intent(Intent.ACTION_VIEW, uri)); } catch(Exception e) { message("No browser available"); }
                }
                return true;
            }
            @Override public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
                if (allowed(request.getUrl())) return null;
                return new WebResourceResponse("text/plain", "UTF-8", new ByteArrayInputStream(new byte[0]));
            }
            @Override public void onReceivedSslError(WebView view, SslErrorHandler handler, SslError error) {
                handler.cancel(); message("TLS certificate rejected. Check the private PC link and device date.");
            }
            @Override public void onReceivedClientCertRequest(WebView view, ClientCertRequest request) { request.cancel(); }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override public void onPermissionRequest(PermissionRequest request) { runOnUiThread(request::deny); }
            @Override public void onGeolocationPermissionsShowPrompt(String origin, GeolocationPermissions.Callback callback) { callback.invoke(origin,false,false); }
            @Override public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback, FileChooserParams params) {
                if (upload!=null) upload.onReceiveValue(null);
                upload=callback;
                Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT);
                intent.addCategory(Intent.CATEGORY_OPENABLE); intent.setType("*/*");
                ArrayList<String> accepted=new ArrayList<>();
                for(String type:params.getAcceptTypes()) {
                    if(type.startsWith("image/") || type.startsWith("audio/") || type.startsWith("video/") || type.equals("application/json")) accepted.add(type);
                }
                if(accepted.isEmpty()) { accepted.add("image/*"); accepted.add("audio/*"); accepted.add("video/*"); accepted.add("application/json"); }
                intent.putExtra(Intent.EXTRA_MIME_TYPES,accepted.toArray(new String[0]));
                intent.putExtra(Intent.EXTRA_ALLOW_MULTIPLE,params.getMode()==FileChooserParams.MODE_OPEN_MULTIPLE);
                intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                try { startActivityForResult(intent,PICK_FILE); } catch(Exception e) { upload.onReceiveValue(null); upload=null;message("No document picker available"); }
                return true;
            }
        });
        web.setDownloadListener((url,agent,disposition,mime,length) -> {
            Uri uri=Uri.parse(url);
            if(!allowed(uri) || !uri.getPath().matches("/api/files/[a-f0-9]{32}")) { message("Only TTV output downloads are allowed");return; }
            pendingDownload=url;
            String safeMime=(mime!=null && (mime.startsWith("image/")||mime.startsWith("audio/")||mime.startsWith("video/")))?mime:"application/octet-stream";
            String extension=android.webkit.MimeTypeMap.getSingleton().getExtensionFromMimeType(safeMime);
            Intent save=new Intent(Intent.ACTION_CREATE_DOCUMENT);save.addCategory(Intent.CATEGORY_OPENABLE);save.setType(safeMime);
            save.putExtra(Intent.EXTRA_TITLE,"TTV-output"+(extension==null?"":"."+extension));
            try { startActivityForResult(save,SAVE_FILE); } catch(Exception e) { message("No save picker available"); }
        });
        root.addView(web,new LinearLayout.LayoutParams(-1,0,1));setContentView(root);
        if(!address.getText().toString().isEmpty()) connect();
    }

    private boolean allowed(Uri uri) {
        return "https".equals(uri.getScheme()) && !pairedHost.isEmpty() && pairedHost.equalsIgnoreCase(uri.getHost())
                && uri.getUserInfo()==null && (uri.getPort()==-1 || uri.getPort()==443);
    }
    private void connect() {
        try {
            Uri uri=Uri.parse(address.getText().toString().trim());String host=uri.getHost();
            if(!"https".equals(uri.getScheme()) || host==null || !host.toLowerCase(Locale.ROOT).matches("[a-z0-9][a-z0-9.-]*\\.ts\\.net")
                    || uri.getUserInfo()!=null || (uri.getPort()!=-1 && uri.getPort()!=443)
                    || (uri.getPath()!=null && !uri.getPath().isEmpty() && !uri.getPath().equals("/")) || uri.getQuery()!=null || uri.getFragment()!=null)
                throw new IllegalArgumentException();
            String nextHost=host.toLowerCase(Locale.ROOT);
            if(!pairedHost.equals(nextHost)) CookieManager.getInstance().removeAllCookies(null);
            pairedHost=nextHost;String url="https://"+pairedHost+"/";
            getPreferences(MODE_PRIVATE).edit().putString("server",url).apply();web.loadUrl(url);
        } catch(Exception e) { message("Use the private HTTPS .ts.net link shown by TTV on your own PC."); }
    }
    private void pairing() {
        new AlertDialog.Builder(this).setTitle("Pair your own devices")
            .setMessage("Keep TTV running from the USB on your PC. Install Tailscale on PC and phone, sign both into your own account, then enable the private phone link in TTV. Paste that HTTPS link here. Enter the TTV access phrase in the studio.\n\nThis app provides no desktop control, shell, device server or broad file access. Pick individual uploads and output save locations with Android's system picker. Online Perchance opens in your normal browser.")
            .setPositiveButton("OK",null).show();
    }
    private void message(String text) { runOnUiThread(() -> Toast.makeText(this,text,Toast.LENGTH_LONG).show()); }

    @Override protected void onActivityResult(int request,int result,Intent data) {
        super.onActivityResult(request,result,data);
        if(request==PICK_FILE) {
            ArrayList<Uri> selected=new ArrayList<>();
            if(result==RESULT_OK && data!=null) {
                if(data.getClipData()!=null) for(int i=0;i<Math.min(120,data.getClipData().getItemCount());i++) selected.add(data.getClipData().getItemAt(i).getUri());
                else if(data.getData()!=null) selected.add(data.getData());
            }
            selected.removeIf(uri -> !"content".equals(uri.getScheme()));
            if(upload!=null) { upload.onReceiveValue(selected.isEmpty()?null:selected.toArray(new Uri[0]));upload=null; }
        } else if(request==SAVE_FILE && result==RESULT_OK && data!=null && data.getData()!=null) {
            Uri destination=data.getData();String url=pendingDownload;pendingDownload="";
            if(!"content".equals(destination.getScheme()) || !allowed(Uri.parse(url))) return;
            String cookie=CookieManager.getInstance().getCookie(url);
            downloads.execute(() -> {
                HttpURLConnection connection=null;
                try {
                    connection=(HttpURLConnection)new URL(url).openConnection();connection.setInstanceFollowRedirects(false);
                    connection.setConnectTimeout(20000);connection.setReadTimeout(120000);
                    if(cookie!=null)connection.setRequestProperty("Cookie",cookie);
                    if(connection.getResponseCode()!=200)throw new Exception("Download refused");
                    try(InputStream input=connection.getInputStream();OutputStream output=getContentResolver().openOutputStream(destination,"w")) {
                        if(output==null)throw new Exception("Save location unavailable");
                        byte[] block=new byte[65536];int n;while((n=input.read(block))!=-1)output.write(block,0,n);
                    }
                    message("TTV output saved");
                } catch(Exception e) { message("Download failed. Unlock the studio and retry."); }
                finally { if(connection!=null)connection.disconnect(); }
            });
        }
    }
    @Override public void onBackPressed() { if(web.canGoBack())web.goBack();else super.onBackPressed(); }
    @Override protected void onDestroy() { if(upload!=null)upload.onReceiveValue(null);web.stopLoading();web.destroy();downloads.shutdownNow();super.onDestroy(); }
}
