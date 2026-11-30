(self.webpackChunkscriptcat=self.webpackChunkscriptcat||[]).push([["411"],{76729(e){"use strict";e.exports=`// @copyright https://github.com/silverwzw/Tampermonkey-Typescript-Declaration

declare const unsafeWindow: Window;

declare type ConfigType = "text" | "checkbox" | "select" | "mult-select" | "number" | "textarea" | "time";

declare interface Config {
  [key: string]: unknown;
  title: string;
  description: string;
  default?: unknown;
  type?: ConfigType;
  bind?: string;
  values?: unknown[];
  password?: boolean;
  // 文本类型时是字符串长度,数字类型时是最大值
  max?: number;
  min?: number;
  rows?: number; // textarea行数
  index: number; // 配置项排序位置
}

declare type UserConfig = { [key: string]: { [key: string]: Config } };

declare const GM_info: {
  version: string;
  scriptWillUpdate: boolean;
  scriptHandler: "ScriptCat";
  scriptUpdateURL?: string;
  // scriptSource: string;
  scriptMetaStr?: string;
  userConfig?: UserConfig;
  userConfigStr?: string;
  isIncognito: boolean;
  sandboxMode: "raw"; // "js" | "raw" | "none";
  userAgentData: {
    brands?: {
      brand: string;
      version: string;
    }[];
    mobile?: boolean;
    platform?: string;
    architecture?: string;
    bitness?: string;
  };
  downloadMode: "native"; // "native" | "disabled" | "browser";
  script: {
    author?: string;
    description?: string;
    // excludes: string[];
    grant: string[];
    header: string;
    // homepage?: string;
    icon?: string;
    icon64?: string;
    includes?: string[];
    // lastModified: number;
    matches: string[];
    name: string;
    namespace?: string;
    // position: number;
    "run-at": string;
    "run-in": string[];
    // resources: string[];
    // unwrap: boolean;
    version: string;
    /* options: {
      awareOfChrome: boolean;
      run_at: string;
      noframes?: boolean;
      compat_arrayLeft: boolean;
      compat_foreach: boolean;
      compat_forvarin: boolean;
      compat_metadata: boolean;
      compat_uW_gmonkey: boolean;
      override: {
        orig_excludes: string[];
        orig_includes: string[];
        use_includes: string[];
        use_excludes: string[];
        [key: string]: any;
      };
      [key: string]: any;
    }; */
    [key: string]: unknown;
  };
  [key: string]: unknown;
};

declare function GM_listValues(): string[];

declare function GM_addValueChangeListener(name: string, listener: GMTypes.ValueChangeListener): number;

declare function GM_removeValueChangeListener(listenerId: number): void;

declare function GM_setValue(name: string, value: any): void;
// 设置多个值, values是一个对象, 键为值的名称, 值为值的内容
declare function GM_setValues(values: { [key: string]: any }): void;

declare function GM_getValue(name: string, defaultValue?: any): any;

// 获取多个值, 如果keysOrDefaults是一个对象, 则使用对象的值作为默认值
declare function GM_getValues(keysOrDefaults: { [key: string]: any } | string[] | null | undefined): {
  [key: string]: any;
};

declare function GM_deleteValue(name: string): void;

// 删除多个值, names是一个字符串数组
declare function GM_deleteValues(names: string[]): void;

// 支持level和label
declare function GM_log(message: string, level?: GMTypes.LoggerLevel, labels?: GMTypes.LoggerLabel): void;

declare function GM_getResourceText(name: string): string | undefined;

declare function GM_getResourceURL(name: string, isBlobUrl?: boolean): string | undefined;

function GM_registerMenuCommand(
  name: string,
  listener?: (inputValue?: any) => void,
  options_or_accessKey?:
    | {
        id?: number | string;
        accessKey?: string; // 菜单快捷键
        autoClose?: boolean; // 默认为 true，false 时点击后不关闭弹出菜单页面
        nested?: boolean; // SC特有配置，默认为 true，false 的话浏览器右键菜单项目由三级菜单升至二级菜单
        individual?: boolean; // SC特有配置，默认为 false，true 表示相同的菜单项不合并显示
      }
    | string
): number;

declare function GM_unregisterMenuCommand(id: number): void;

/**
 * 注册一个菜单输入框, 允许用户输入值, 并在输入完成后用回调函数
 */
declare function CAT_registerMenuInput(
  name: string,
  listener?: (inputValue?: any) => void,
  options_or_accessKey?:
    | {
        id?: number | string;
        accessKey?: string; // 菜单快捷键
        autoClose?: boolean; // 默认为 true，false 时点击后不关闭弹出菜单页面
        nested?: boolean; // SC特有配置，默认为 true，false 的话浏览器右键菜单项目由三级菜单升至二级菜单
        individual?: boolean; // SC特有配置，默认为 false，true 表示相同的菜单项不合并显示
        // 可选输入框
        inputType?: "text" | "number" | "boolean";
        title?: string; // title 只适用于输入框类型
        inputLabel?: string;
        inputDefaultValue?: string | number | boolean;
        inputPlaceholder?: string;
      }
    | string
): number;

declare const CAT_unregisterMenuInput: typeof GM_unregisterMenuCommand;

/**
 * 当使用 @early-start 时，可以使用此函数来等待脚本完全加载完成
 */
declare function CAT_scriptLoaded(): Promise<void>;

declare function GM_openInTab(url: string, options: GMTypes.OpenTabOptions): GMTypes.Tab | undefined;
declare function GM_openInTab(url: string, loadInBackground: boolean): GMTypes.Tab | undefined;
declare function GM_openInTab(url: string): GMTypes.Tab | undefined;

declare function GM_xmlhttpRequest(details: GMTypes.XHRDetails): GMTypes.AbortHandle<void>;

declare function GM_download(details: GMTypes.DownloadDetails<string | Blob | File>): GMTypes.AbortHandle<boolean>;
declare function GM_download(url: string, filename: string): GMTypes.AbortHandle<boolean>;

declare function GM_getTab(callback: (tab: object) => void): void;

declare function GM_saveTab(tab: object): Promise<void>;

declare function GM_getTabs(callback: (tabs: { [key: number]: object }) => void): void;

declare function GM_notification(details: GMTypes.NotificationDetails, ondone?: GMTypes.NotificationOnDone): void;
declare function GM_notification(
  text: string,
  title: string,
  image: string,
  onclick?: GMTypes.NotificationOnClick
): void;

declare function GM_closeNotification(id: string): void;

declare function GM_updateNotification(id: string, details: GMTypes.NotificationDetails): void;

declare function GM_setClipboard(data: string, info?: string | { type?: string; mimetype?: string }): void;

declare function GM_addElement(tag: string, attributes: Record<string, string | number | boolean>): HTMLElement;
declare function GM_addElement(
  parentNode: Node,
  tag: string,
  attrs: Record<string, string | number | boolean>
): HTMLElement;

declare function GM_addStyle(css: string): HTMLStyleElement;

// name和domain不能都为空
declare function GM_cookie(
  action: GMTypes.CookieAction,
  details: GMTypes.CookieDetails,
  ondone: (cookie: GMTypes.Cookie[], error: unknown | undefined) => void
): void;
 
/**
 * GM.* API (兼容 Greasemonkey4/Tampermonkey 4+ 的 Promise 风格)
 */
declare const GM: {
  /** 脚本信息 */
  readonly info: typeof GM_info;

  /** 获取一个值 */
  getValue<T = any>(name: string, defaultValue?: T): Promise<T>;

  /** 获取多个值, 如果keysOrDefaults是一个对象, 则使用对象的值作为默认值 */
  getValues(keysOrDefaults: { [key: string]: any } | string[] | null | undefined): Promise<{ [key: string]: any }>;

  /** 设置一个值 */
  setValue(name: string, value: any): Promise<void>;

  /** 设置多个值, values是一个对象, 键为值的名称, 值为值的内容 */
  setValues(values: { [key: string]: any }): Promise<void>;

  /** 删除一个值 */
  deleteValue(name: string): Promise<void>;

  /** 删除多个值, names是一个字符串数组 */
  deleteValues(names: string[]): Promise<void>;

  /** 获取所有已保存值的 key 列表 */
  listValues(): Promise<string[]>;

  /** 值变更监听 */
  addValueChangeListener(name: string, listener: GMTypes.ValueChangeListener): Promise<number>;
  removeValueChangeListener(listenerId: number): Promise<void>;

  /** 支持level和label */
  log(message: string, level?: GMTypes.LoggerLevel, labels?: GMTypes.LoggerLabel): Promise<void>;

  /** 获取资源文本 */
  getResourceText(name: string): Promise<string | undefined>;

  /** 获取资源URL */
  getResourceURL(name: string, isBlobUrl?: boolean): Promise<string | undefined>;

  /** 注册菜单 */
  registerMenuCommand(
    name: string,
    listener?: (inputValue?: any) => void,
    options_or_accessKey?:
      | {
          id?: number | string;
          accessKey?: string; // 菜单快捷键
          autoClose?: boolean; // 默认为 true
          title?: string; // 菜单提示
          // ScriptCat 扩展
          icon?: string; // 菜单图标
          // ScriptCat 扩展
          closeOnClick?: boolean; // 点击菜单后是否关闭, 与autoClose含义相同
        }
      | string
  ): Promise<number | string | undefined>;

  /** 注销菜单 */
  unregisterMenuCommand(id: number | string): Promise<void>;

  /** 样式注入 */
  addStyle(css: string): Promise<HTMLStyleElement>;

  /** 通知 */
  notification(details: GMTypes.NotificationDetails, ondone?: GMTypes.NotificationOnDone): Promise<void>;
  notification(text: string, title: string, image: string, onclick?: GMTypes.NotificationOnClick): Promise<void>;
  closeNotification(id: string): Promise<void>;
  updateNotification(id: string, details: GMTypes.NotificationDetails): Promise<void>;

  /** 设置剪贴板 */
  setClipboard(data: string, info?: string | { type?: string; mimetype?: string }): Promise<void>;

  /** 添加元素 */
  addElement(tag: string, attributes: Record<string, string | number | boolean>): Promise<HTMLElement>;
  addElement(parentNode: Node, tag: string, attrs: Record<string, string | number | boolean>): Promise<HTMLElement>;

  /** XMLHttpRequest */
  xmlHttpRequest(details: GMTypes.XHRDetails): Promise<GMTypes.XHRResponse>;

  /** 下载 */
  download(details: GMTypes.DownloadDetails<string | Blob | File>): Promise<boolean>;
  download(url: string, filename: string): Promise<boolean>;

  /** Tab 存储 */
  getTab(): Promise<object>;
  saveTab(tab: object): Promise<void>;
  getTabs(): Promise<{ [key: number]: object }>;

  /** 打开新标签页 */
  openInTab(url: string, options: GMTypes.OpenTabOptions): Promise<GMTypes.Tab | undefined>;
  openInTab(url: string, loadInBackground: boolean): Promise<GMTypes.Tab | undefined>;
  openInTab(url: string): Promise<GMTypes.Tab | undefined>;

  /** Cookie 操作 */
  cookie(action: GMTypes.CookieAction, details: GMTypes.CookieDetails): Promise<GMTypes.Cookie[]>;
};

/**
 * 设置浏览器代理
 * @deprecated 正式版中已废弃,后续可能会在beta版本中添加
 */
declare function CAT_setProxy(rule: CATType.ProxyRule[] | string): void;

/**
 * 清理所有代理规则
 * @deprecated 正式版中已废弃,后续可能会在beta版本中添加
 */
declare function CAT_clearProxy(): void;

/**
 * 输入x、y,模拟真实点击
 * @deprecated 正式版中已废弃,后续可能会在beta版本中添加
 */
declare function CAT_click(x: number, y: number): void;

/**
 * 打开脚本的用户配置页面
 */
declare function CAT_userConfig(): void;

/**
 * 操控管理器设置的储存系统,将会在目录下创建一个app/uuid目录供此 API 使用,如果指定了baseDir参数,则会使用baseDir作为基础目录
 * 上传时默认覆盖同名文件
 * @param action 操作类型 list 列出指定目录所有文件, upload 上传文件, download 下载文件, delete 删除文件, config 打开配置页, 暂时不提供move/mkdir等操作
 * @param details
 */
declare function CAT_fileStorage(
  action: "list",
  details: {
    // 文件路径
    path?: string;
    // 基础目录,如果未设置,则将脚本uuid作为目录
    baseDir?: string;
    onload?: (files: CATType.FileStorageFileInfo[]) => void;
    onerror?: (error: CATType.FileStorageError) => void;
  }
): void;
declare function CAT_fileStorage(
  action: "download",
  details: {
    file: CATType.FileStorageFileInfo; // 某些平台需要提供文件的hash值,所以需要传入文件信息
    onload: (data: Blob) => void;
    // onprogress?: (progress: number) => void;
    onerror?: (error: CATType.FileStorageError) => void;
    // public?: boolean;
  }
): void;
declare function CAT_fileStorage(
  action: "delete",
  details: {
    path: string;
    onload?: () => void;
    onerror?: (error: CATType.FileStorageError) => void;
    // public?: boolean;
  }
): void;
declare function CAT_fileStorage(
  action: "upload",
  details: {
    path: string;
    // 基础目录,如果未设置,则将脚本uuid作为目录
    baseDir?: string;
    data: Blob;
    onload?: () => void;
    // onprogress?: (progress: number) => void;
    onerror?: (error: CATType.FileStorageError) => void;
    // public?: boolean;
  }
): void;
declare function CAT_fileStorage(action: "config"): void;

/**
 * 脚本猫后台脚本重试, 当你的脚本出现错误时, 可以reject返回此错误, 以便脚本猫重试
 * 重试时间请注意不要与脚本执行时间冲突, 否则可能会导致重复执行, 最小重试时间为5s
 * @class CATRetryError
 */
declare class CATRetryError {
  /**
   * constructor 构造函数
   * @param {string} message 错误信息
   * @param {number} seconds x秒后重试, 单位秒
   */
  constructor(message: string, seconds: number);

  /**
   * constructor 构造函数
   * @param {string} message 错误信息
   * @param {Date} date 重试时间, 指定时间后重试
   */
  constructor(message: string, date: Date);
}

declare namespace CATType {
  interface ProxyRule {
    proxyServer: ProxyServer;
    matchUrl: string[];
  }

  type ProxyScheme = "http" | "https" | "quic" | "socks4" | "socks5";

  interface ProxyServer {
    scheme?: ProxyScheme;
    host: string;
    port?: number;
  }

  interface FileStorageError {
    // 错误码 -1 未知错误 1 用户未配置文件储存源 2 文件储存源配置错误 3 路径不存在
    // 4 上传失败 5 下载失败 6 删除失败 7 不允许的文件路径 8 网络类型的错误
    code: -1 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8;
    error: string;
  }

  interface FileStorageFileInfo {
    // 文件名
    name: string;
    // 文件路径
    path: string;
    // 储存空间绝对路径
    absPath: string;
    // 文件大小
    size: number;
    // 文件摘要
    digest: string;
    // 文件创建时间
    createtime: number;
    // 文件修改时间
    updatetime: number;
  }

  type CATFileStorageDetails = {
    baseDir: string;
    path: string;
    filename: any;
    file: FileStorageFileInfo;
    data?: string;
  };
}

declare namespace GMTypes {
  type CookieAction = "list" | "delete" | "set";

  type LoggerLevel = "debug" | "info" | "warn" | "error";

  type LoggerLabel = {
    [key: string]: string | boolean | number | undefined;
  };

  interface CookieDetailsPartitionKeyType {
    topLevelSite?: string;
  }

  interface CookieDetails {
    url?: string;
    name?: string;
    value?: string;
    domain?: string;
    path?: string;
    secure?: boolean;
    session?: boolean;
    httpOnly?: boolean;
    expirationDate?: number;
    partitionKey?: CookieDetailsPartitionKeyType;
  }

  interface Cookie {
    domain: string;
    name: string;
    value: string;
    session: boolean;
    hostOnly: boolean;
    expirationDate?: number;
    path: string;
    httpOnly: boolean;
    secure: boolean;
    sameSite: "unspecified" | "no_restriction" | "lax" | "strict";
  }

  // tabid是只有后台脚本监听才有的参数
  type ValueChangeListener = (
    name: string,
    oldValue: unknown,
    newValue: unknown,
    remote: boolean,
    tabid?: number
  ) => unknown;

  interface OpenTabOptions {
    /**
     * 决定新标签页是否在打开时获得焦点。
     *
     * - \`true\` → 新标签页会立即切换到前台。
     * - \`false\` → 新标签页在后台打开，不会打断当前页面的焦点。
     *
     * 默认值：true
     */
    active?: boolean;

    /**
     * 决定新标签页插入位置。
     *
     * - 如果是 \`boolean\`：
     *   - \`true\` → 插入在当前标签页之后。
     *   - \`false\` → 插入到窗口末尾。
     * - 如果是 \`number\`：
     *   - \`0\` → 插入到当前标签前一格。
     *   - \`1\` → 插入到当前标签后一格。
     *
     * 默认值：true
     */
    insert?: boolean | number;

    /**
     * 决定是否设置父标签页（即 \`openerTabId\`）。
     *
     * - \`true\` → 浏览器能追踪由哪个标签打开的子标签，
     *   有助于某些扩展（如标签树管理器）识别父子关系。
     *
     * 默认值：true
     */
    setParent?: boolean;

    /**
     * 是否在隐私窗口（无痕模式）中打开标签页。
     *
     * 注意：ScriptCat 的 manifest.json 配置了 \`"incognito": "split"\`，
     * 在 normal window 中执行时，tabId/windowId 将不可用，
     * 只能执行「打开新标签页」动作。
     *
     * 默认值：false
     */
    incognito?: boolean;

    /**
     * 历史兼容字段，仅 TM 支持。
     * 语义与 \`active\` **相反**：
     *
     * - \`true\` → 等价于 \`active = false\`（后台加载）。
     * - \`false\` → 等价于 \`active = true\`（前台加载）。
     *
     * ⚠️ 不推荐使用：与 \`active\` 功能重复且容易混淆。
     *
     * 默认值：false
     * @deprecated 请使用 \`active\` 替代
     */
    loadInBackground?: boolean;

    /**
     * 是否将新标签页固定（pin）在浏览器标签栏左侧。
     *
     * - \`true\` → 新标签页为固定状态。
     * - \`false\` → 普通标签页。
     *
     * 默认值：false
     */
    pinned?: boolean;

    /**
     * 使用 \`window.open\` 打开新标签，而不是 \`chrome.tabs.create\`
     * 在打开一些特殊协议的链接时很有用，例如 \`vscode://\`, \`m3u8dl://\`
     * 其他参数在这个打开方式下无效
     *
     * 相关：Issue #178 #1043
     * 默认值：false
     */
    useOpen?: boolean;
  }

  type SWOpenTabOptions = OpenTabOptions & Required<Pick<OpenTabOptions, "active">>;

  /**
   * XMLHttpRequest readyState 状态值
   * @see https://developer.mozilla.org/en-US/docs/Web/API/XMLHttpRequest/readyState
   */
  type ReadyState =
    | 0 // UNSENT
    | 1 // OPENED
    | 2 // HEADERS_RECEIVED
    | 3 // LOADING
    | 4; // DONE

  interface XHRResponse {
    finalUrl?: string;
    readyState?: ReadyState;
    responseHeaders?: string;
    status?: number;
    statusText?: string;
    response?: string | Blob | ArrayBuffer | Document | ReadableStream<Uint8Array<ArrayBufferLike>> | null | undefined;
    responseText?: string | undefined;
    responseXML?: Document | null | undefined;
    responseType?: "text" | "arraybuffer" | "blob" | "json" | "document" | "stream" | "";
  }

  interface XHRProgress extends XHRResponse {
    done: number;
    lengthComputable: boolean;
    loaded: number;
    position?: number;
    total: number;
    totalSize: number;
  }

  type Listener<OBJ> = (event: OBJ) => unknown;
  type ContextType = unknown;

  type GMXHRDataType = string | Blob | File | BufferSource | FormData | URLSearchParams;

  interface XHRDetails {
    method?: "GET" | "HEAD" | "POST" | "PUT" | "DELETE" | "PATCH" | "OPTIONS";
    url: string | URL | File | Blob;
    headers?: { [key: string]: string };
    data?: GMXHRDataType;
    cookie?: string;
    binary?: boolean;
    timeout?: number;
    context?: ContextType;
    responseType?: "text" | "arraybuffer" | "blob" | "json" | "document" | "stream"; // stream 在当前版本是一个较为简陋的实现
    overrideMimeType?: string;
    anonymous?: boolean;
    mozAnon?: boolean; // 发送请求时不携带cookie (兼容Greasemonkey)
    fetch?: boolean;
    user?: string;
    password?: string;
    nocache?: boolean;
    revalidate?: boolean; // 强制重新验证缓存内容：允许缓存，但必须在使用缓存内容之前重新验证
    redirect?: "follow" | "error" | "manual"; // 为了与tm保持一致, 在v0.17.0后废弃maxRedirects, 使用redirect替代, 会强制使用fetch模式
    cookiePartition?: Record<string, any> & {
      topLevelSite?: string; // 表示分区 cookie 的顶部帧站点
    }; // 包含用于发送和接收的分区 cookie 的分区键 https://developer.mozilla.org/en-US/docs/Mozilla/Add-ons/WebExtensions/API/cookies#storage_partitioning
    context?: any; // 自定义值，传递给响应的 response.context 属性

    onload?: Listener<XHRResponse>;
    onloadstart?: Listener<XHRResponse>;
    onloadend?: Listener<XHRResponse>;
    onprogress?: Listener<XHRProgress>;
    onreadystatechange?: Listener<XHRResponse>;
    ontimeout?: Listener<XHRResponse>;
    onabort?: Listener<XHRResponse>;
    onerror?: (err: string | (XHRResponse & { error: string })) => void;
  }

  interface AbortHandle<RETURN_TYPE> {
    abort(): RETURN_TYPE;
  }

  interface DownloadError {
    error: "not_enabled" | "not_whitelisted" | "not_permitted" | "not_supported" | "not_succeeded" | "unknown";
    details?: string;
  }

  interface DownloadDetails<URL> {
    // TM/SC 标准参数
    url: URL;
    name: string;
    headers?: { [key: string]: string };
    saveAs?: boolean;
    conflictAction?: "uniquify" | "overwrite" | "prompt";

    // 其他参数
    timeout?: number; // SC/VM
    anonymous?: boolean; // SC/VM
    context?: ContextType; // SC/VM
    user?: string; // SC/VM
    password?: string; // SC/VM

    method?: "GET" | "POST"; // SC
    downloadMode?: "native" | "browser"; // SC
    cookie?: string; // SC

    // TM/SC 标准回调
    onload?: Listener<object>;
    onerror?: Listener<DownloadError>;
    onprogress?: Listener<{
      done: number;
      lengthComputable: boolean;
      loaded: number;
      position?: number;
      total: number;
      totalSize: number;
    }>;
    ontimeout?: (arg1?: any) => void;
  }

  interface NotificationThis extends NotificationDetails {
    id: string;
  }

  type NotificationOnClickEvent = {
    event: "click" | "buttonClick";
    id: string;
    isButtonClick: boolean;
    buttonClickIndex: number | undefined;
    byUser: boolean | undefined;
    preventDefault: () => void;
    highlight: NotificationDetails["highlight"];
    image: NotificationDetails["image"];
    silent: NotificationDetails["silent"];
    tag: NotificationDetails["tag"];
    text: NotificationDetails["tag"];
    timeout: NotificationDetails["timeout"];
    title: NotificationDetails["title"];
    url: NotificationDetails["url"];
  };
  type NotificationOnClick = (this: NotificationThis, event: NotificationOnClickEvent) => unknown;
  type NotificationOnDone = (this: NotificationThis, user?: boolean) => unknown;

  interface NotificationButton {
    title: string;
    iconUrl?: string;
  }

  interface NotificationDetails {
    text?: string;
    title?: string;
    tag?: string;
    image?: string;
    highlight?: boolean;
    silent?: boolean;
    timeout?: number;
    url?: string;
    onclick?: NotificationOnClick;
    ondone?: NotificationOnDone;
    progress?: number;
    oncreate?: NotificationOnClick;
    // 只能存在2个
    buttons?: NotificationButton[];
  }

  interface Tab {
    close(): void;
    onclose?: () => void;
    closed?: boolean;
    name?: string;
  }

  type GMClipboardInfo = string | { type?: string; mimetype?: string };
}
`},82082(e,t,r){let n=r(78401);e.exports={compatMap:{CAT_userConfig:[{type:"scriptcat",versionConstraint:">=0.11.0-beta"}],CAT_fileStorage:[{type:"scriptcat",versionConstraint:">=0.11.0"}],CAT_registerMenuInput:[{type:"scriptcat",versionConstraint:">=0.17.0-beta.2"}],CAT_unregisterMenuInput:[{type:"scriptcat",versionConstraint:">=0.17.0-beta.2"}],CAT_scriptLoaded:[{type:"scriptcat",versionConstraint:">=1.1.0-beta"}],"CAT.agent.conversation":[{type:"scriptcat",versionConstraint:">=1.4.0-beta"}],"CAT.agent.skills":[{type:"scriptcat",versionConstraint:">=1.4.0-beta"}],"CAT.agent.dom":[{type:"scriptcat",versionConstraint:">=1.4.0-beta"}],"CAT.agent.task":[{type:"scriptcat",versionConstraint:">=1.4.0-beta"}],"CAT.agent.opfs":[{type:"scriptcat",versionConstraint:">=1.4.0-beta"}],...n.compatMap},gmPolyfillOverride:{...n.gmPolyfillOverride}}},85590(e,t,r){let n=r(64725);e.exports={compatMap:{...n.compatMap,nonFunctional:{...n.compatMap.nonFunctional,background:[],crontab:[],cloudCat:[],cloudServer:[],exportValue:[],exportCookie:[],scriptUrl:[],storageName:[],"early-start":[],"require-css":[],allFrames:[]}}}},94930(e,t,r){"use strict";r.d(t,{s:()=>i});let n={parserOptions:{ecmaVersion:"latest",sourceType:"script",ecmaFeatures:{globalReturn:!0}},globals:{CATRetryError:"readonly",CAT_fileStorage:"readonly",CAT_userConfig:"readonly",CAT_registerMenuInput:"readonly",CAT_unregisterMenuInput:"readonly",CAT_scriptLoaded:"readonly",CAT:"readonly"},rules:{"constructor-super":["error"],"for-direction":["error"],"getter-return":["warn"],"no-async-promise-executor":["error"],"no-case-declarations":["error"],"no-class-assign":["error"],"no-compare-neg-zero":["error"],"no-cond-assign":["warn"],"no-const-assign":["error"],"no-constant-condition":["error"],"no-control-regex":["error"],"no-debugger":["error"],"no-delete-var":["error"],"no-dupe-args":["error"],"no-dupe-class-members":["error"],"no-dupe-else-if":["error"],"no-dupe-keys":["error"],"no-duplicate-case":["error"],"no-empty":["error",{allowEmptyCatch:!0}],"no-empty-character-class":["error"],"no-empty-pattern":["error"],"no-ex-assign":["error"],"no-extra-boolean-cast":["error"],"no-extra-semi":["error"],"no-fallthrough":["error"],"no-func-assign":["error"],"no-global-assign":["warn"],"no-import-assign":["error"],"no-inner-declarations":["error"],"no-invalid-regexp":["error"],"no-irregular-whitespace":["error"],"no-loss-of-precision":["error"],"no-misleading-character-class":["error"],"no-mixed-spaces-and-tabs":["error"],"no-new-symbol":["error"],"no-nonoctal-decimal-escape":["error"],"no-obj-calls":["error"],"no-octal":["error"],"no-prototype-builtins":["error"],"no-redeclare":["error",{builtinGlobals:!1}],"no-regex-spaces":["error"],"no-self-assign":["error"],"no-setter-return":["warn"],"no-shadow-restricted-names":["error"],"no-sparse-arrays":["error"],"no-this-before-super":["error"],"no-undef":["warn"],"no-unexpected-multiline":["error"],"no-unreachable":["error"],"no-unsafe-finally":["error"],"no-unsafe-negation":["error"],"no-unsafe-optional-chaining":["error"],"no-unused-labels":["error"],"no-unused-vars":["warn"],"no-useless-backreference":["error"],"no-useless-catch":["error"],"no-useless-escape":["error",{allowRegexCharacters:["-","&","/"]}],"no-with":["error"],"require-yield":["error"],"use-isnan":["error"],"valid-typeof":["error"],...r(27941).configs.recommended.rules},env:{es6:!0,browser:!0,greasemonkey:!0}};n.rules["userscripts/align-attributes"]=["off"],n.rules["userscripts/require-download-url"]=["warn"],n.rules["userscripts/better-use-match"]=["off"],n.rules["userscripts/require-name"]=["off"],n.rules["userscripts/no-invalid-metadata"]=["off"];let i=JSON.stringify(n,null,2)},93212(e,t,r){"use strict";r.d(t,{H:()=>i,p:()=>n});class n{zipObject;constructor(e){this.zipObject=e}read(e){return this.zipObject.async(e||"string")}}class i{zip;path;modifiedDate;constructor(e,t,r){this.zip=e,this.path=t,r&&r.modifiedDate&&(this.modifiedDate=r.modifiedDate)}async write(e){let t={};this.modifiedDate&&(t.date=new Date(this.modifiedDate));let r="string"==typeof e?e:new Uint8Array(await e.arrayBuffer());this.zip.file(this.path,r,t)}}},41968(e,t,r){"use strict";if(r.d(t,{A:()=>i}),/^(1709|644)$/.test(r.j))var n=r(93212);class i{zip;basePath;constructor(e,t){this.zip=e,this.basePath=t||""}async verify(){}async open(e){let t=e.name,r=this.zip.file(t);if(r)return new n.p(r);throw Error("File not found")}async openDir(e){return new i(this.zip,e)}async create(e,t){return new n.H(this.zip,e,t)}async createDir(e,t){}async delete(e){this.zip.remove(e)}async list(){let e=[];for(let[t,r]of Object.entries(this.zip.files)){let n=r.date.getTime();e.push({name:t,path:t,size:0,digest:"",createtime:n,updatetime:n})}return e}async getDirUrl(){throw Error("Method not implemented.")}}},10108(e,t,r){"use strict";r.d(t,{Kj:()=>a,Ng:()=>o,_z:()=>s});var n=r(6502),i=r(23717);async function s(e,t,r){let s=await e.sendMessage({action:t,data:r}),o=n.A.getInstance().logger().with({action:t,data:r,response:s});if(o.trace("sendMessage"),s?.code)throw console.error(s),s.message;try{return s.data}catch(e){o.trace("Invalid response data",i.A.E(e));return}}function o(e,t,r){return e.connect({action:t,data:r})}class a{msgSender;prefix;constructor(e,t){this.msgSender=e,this.prefix=t,this.prefix&&!this.prefix.endsWith("/")?this.prefix+="/":this.prefix=""}do(e,t){return s(this.msgSender,`${this.prefix}${e}`,t)}async doThrow(e,t){let r=await s(this.msgSender,`${this.prefix}${e}`,t);if(!r)throw Error(`doThrow: ${this.prefix}${e}`);return r}}},75918(e,t,r){"use strict";r.d(t,{Dz:()=>o,fh:()=>a});var n=r(80413),i=r(11104);let s=new n.A;class o{backgroundPrimary;constructor(e=!1){this.backgroundPrimary=e}connect(e){return new Promise(t=>{let r=chrome.runtime.connect();r.postMessage(e),t(new a(r))})}sendMessage(e){return new Promise(t=>{chrome.runtime.sendMessage(e,e=>{let r=chrome.runtime.lastError;r&&console.error("chrome.runtime.lastError in chrome.runtime.sendMessage:",r),t(e),t=null})})}tryEnableUserScriptConnectionListener=(...e)=>{};tryEnableUserScriptMessageListener=(...e)=>{};onConnect(e){if(chrome.runtime.onConnect.addListener(t=>{let r=t,n=chrome.runtime.lastError;n&&console.error("chrome.runtime.lastError in chrome.runtime.onConnect",n);let i=t=>{let n=r;null!==n&&(r=null,n.onMessage.removeListener(i),e(t,new a(n)))};r.onMessage.addListener(i)}),this.backgroundPrimary){let t=()=>{try{chrome.runtime.onUserScriptConnect.addListener(t=>{let r=t,n=chrome.runtime.lastError;n&&console.error("chrome.runtime.lastError in chrome.runtime.onUserScriptConnect:",n);let i=t=>{let n=r;null!==n&&(r=null,n.onMessage.removeListener(i),e(t,new a(n)))};r.onMessage.addListener(i)}),t=null}catch{}};this.tryEnableUserScriptConnectionListener=()=>{"function"==typeof chrome.runtime.onUserScriptConnect?.addListener&&t&&t()},this.tryEnableUserScriptConnectionListener()}}onMessage(e){if(chrome.runtime.onMessage.addListener((t,r,n)=>{let i=chrome.runtime.lastError;return i?(console.error("chrome.runtime.lastError in chrome.runtime.onMessage:",i),!1):t?.type==="userScripts.LISTEN_CONNECTIONS"&&this.backgroundPrimary?("function"==typeof chrome.runtime.onUserScriptConnect?.addListener&&"function"==typeof chrome.runtime.onUserScriptMessage?.addListener?(this.tryEnableUserScriptConnectionListener(),this.tryEnableUserScriptMessageListener(),n(!0)):n(!1),!1):"string"==typeof t.action?e(t,n,r):void 0}),this.backgroundPrimary){let t=()=>{try{chrome.runtime.onUserScriptMessage.addListener((t,r,n)=>{let i=chrome.runtime.lastError;if("string"==typeof t.action)return i?(console.error("chrome.runtime.lastError in chrome.runtime.onUserScriptMessage:",i),!1):e(t,n,r)}),t=null}catch{}};this.tryEnableUserScriptMessageListener=()=>{"function"==typeof chrome.runtime.onUserScriptMessage?.addListener&&t&&t()},this.tryEnableUserScriptMessageListener()}}}class a{listenerId=`${(0,i.g)()}`;con;isSelfDisconnected=!1;constructor(e){this.con=e;let t=e=>{s.emit(`onMessage:${this.listenerId}`,e)},r=()=>{let e=this.con;null!==e&&(this.con=null,s.removeAllListeners(`cleanup:${this.listenerId}`),e.onMessage.removeListener(t),e.onDisconnect.removeListener(r),s.emit(`onDisconnect:${this.listenerId}`,this.isSelfDisconnected),s.removeAllListeners(`onDisconnect:${this.listenerId}`),s.removeAllListeners(`onMessage:${this.listenerId}`))};e.onMessage.addListener(t),e.onDisconnect.addListener(r),s.once(`cleanup:${this.listenerId}`,r)}sendMessage(e){if(!this.con)throw console.warn("Attempted to sendMessage on a disconnected port."),Error("Attempted to sendMessage on a disconnected port.");this.con.postMessage(e)}onMessage(e){if(!this.con)throw console.error("onMessage Invalid Port"),Error("onMessage Invalid Port");s.addListener(`onMessage:${this.listenerId}`,e)}disconnect(e){if(!this.con){if(e)return;throw console.warn("Attempted to disconnect on a disconnected port."),Error("Attempted to disconnect on a disconnected port.")}this.isSelfDisconnected=!0,this.con?.disconnect(),s.emit(`cleanup:${this.listenerId}`)}onDisconnect(e){if(!this.con)throw console.error("onDisconnect Invalid Port"),Error("onDisconnect Invalid Port");s.once(`onDisconnect:${this.listenerId}`,e)}getPort(){if(!this.con)throw console.error("Port is already disconnected."),Error("Port is already disconnected.");return this.con}}},27114(e,t,r){"use strict";r.d(t,{S:()=>s});var n=r(70143);class i{get(e){return new Promise(t=>{chrome.storage.session.get(e,r=>{let n=chrome.runtime.lastError;n&&console.error("chrome.runtime.lastError in chrome.storage.session.get:",n),t(r[e])})})}set(e,t){return new Promise(r=>{chrome.storage.session.set({[e]:t},()=>{let e=chrome.runtime.lastError;e&&console.error("chrome.runtime.lastError in chrome.storage.session.set:",e),r()})})}batchSet(e){return new Promise(t=>{chrome.storage.session.set(e,()=>{let e=chrome.runtime.lastError;e&&console.error("chrome.runtime.lastError in chrome.storage.session.set:",e),t()})})}has(e){return new Promise(t=>{chrome.storage.session.get(e,r=>{let n=chrome.runtime.lastError;n&&console.error("chrome.runtime.lastError in chrome.storage.session.get:",n),t(void 0!==r[e])})})}del(e){return new Promise(t=>{chrome.storage.session.remove(e,()=>{let e=chrome.runtime.lastError;e&&console.error("chrome.runtime.lastError in chrome.storage.session.remove:",e),t()})})}dels(e){return new Promise(t=>{chrome.storage.session.remove(e,()=>{let e=chrome.runtime.lastError;e&&console.error("chrome.runtime.lastError in chrome.storage.session.remove:",e),t()})})}clear(){return new Promise(e=>{chrome.storage.session.clear(()=>{let t=chrome.runtime.lastError;t&&console.error("chrome.runtime.lastError in chrome.storage.session.clear:",t),e()})})}list(){return new Promise(e=>{chrome.storage.session.get(null,t=>{let r=chrome.runtime.lastError;r&&console.error("chrome.runtime.lastError in chrome.storage.session.get:",r),e(Object.keys(t))})})}}let s=new class extends i{async getOrSet(e,t){let r=await this.get(e);return r||(r=await t(),this.set(e,r)),r}tx(e,t){return(0,n.e)(e,()=>{let r,n={action:0},i=e=>{n.action=1,n.newVal=e},s=()=>{n.action=2,n.newVal=void 0};return this.get(e).then(e=>t(e,{set:i,del:s})).then(t=>(r=t,1===n.action)?this.set(e,n.newVal):2===n.action?this.del(e):void 0).then(()=>r)})}incr(e,t){return this.tx(e,(e,r)=>(e=(e||0)+t,r.set(e),e))}}},94778(e,t,r){"use strict";r.d(t,{kk:()=>n});let n="importFile:"},76483(e,t,r){"use strict";if(r.d(t,{Pm:()=>s,VH:()=>c,Xb:()=>l,bY:()=>o,eg:()=>i,qv:()=>a}),3295!=r.j)var n=r(8330);let i=3295!=r.j?n.rE:null,s=!1,o="https://discord.gg/JF76nHCCM7",a="https://docs.scriptcat.org",c="https://ext.scriptcat.org/",l=644==r.j?c+"api/v1/":null},6502(e,t,r){"use strict";r.d(t,{A:()=>i});var n=r(23717);class i{static instance;static getInstance(){return i.instance}static logger(...e){return i.getInstance().logger(...e)}writer;level="info";consoleLevel="warn";labels;constructor(e){this.writer=e.writer,this.level=e.level||this.level,this.labels=e.labels||{},void 0!==e.consoleLevel&&(this.consoleLevel=e.consoleLevel),i.instance||(i.instance=this)}logger(...e){return new n.A(this,this.labels,...e)}}},23717(e,t,r){"use strict";r.d(t,{A:()=>s});var n=r(89991);let i={none:0,trace:10,debug:100,info:1e3,warn:1e4,error:1e5};class s{core;label;constructor(e,...t){this.core=e,this.label=t}log(e,t,...r){let s,o=function(...e){let t={};return e.forEach(e=>{e.forEach(e=>{Object.keys(e).forEach(r=>{t[r]=e[r]})})}),t}(this.label,r);i[e]>=i[this.core.level]&&this.core.writer.write(e,t,o);try{s=JSON.stringify(o)}catch(e){s=o,console.error("Logger label JSON stringify error:",e)}if("none"!==this.core.consoleLevel&&i[e]>=i[this.core.consoleLevel]){"object"==typeof t&&(t=JSON.stringify(t));let r=`${(0,n.U)(new Date,"YYYY-MM-DD HH:mm:ss")} [${e}] ${t}`;switch(e){case"error":console.error(r,s);break;case"warn":console.warn(r,s);break;default:console.info(r,s)}}}with(...e){return new s(this.core,...this.label,...e)}trace(e,...t){this.log("trace",e,...t)}debug(e,...t){this.log("debug",e,...t)}info(e,...t){this.log("info",e,...t)}warn(e,...t){this.log("warn",e,...t)}error(e,...t){this.log("error",e,...t)}static E(e){return"string"==typeof e?{error:e}:e instanceof Error?(console.error(e),{error:e.message}):"object"==typeof e?e:{}}}},25830(e,t,r){"use strict";r.d(t,{A:()=>n});class n{msgSender;action;constructor(e,t="logger"){this.msgSender=e,this.action=t}write(e,t,r){this.msgSender.sendMessage({action:this.action,data:{id:0,level:e,message:t,label:r,createtime:Date.now()}})}}},71189(e,t,r){"use strict";let n,i;function s(){return i?Promise.resolve(i):(n||(n=new Promise(e=>{chrome.storage.local.get(t=>{let r=chrome.runtime.lastError;r&&console.error("chrome.runtime.lastError in chrome.storage.local.get:",r),n=void 0,e(i=t||{})})})),n)}function o(e,t){return"string"==typeof e?Promise.all([s().then(r=>{r[e]=t}),new Promise(r=>{chrome.storage.local.set({[e]:t},()=>{let e=chrome.runtime.lastError;e&&console.error("chrome.runtime.lastError in chrome.storage.local.set:",e),r()})})]).then(()=>t):Promise.all([s().then(t=>{Object.assign(t,e)}),new Promise(t=>{chrome.storage.local.set(e,()=>{let e=chrome.runtime.lastError;e&&console.error("chrome.runtime.lastError in chrome.storage.local.set:",e),t()})})]).then(()=>void 0)}function a(e,t){return new Promise(r=>{chrome.storage.local.set({[e]:t},()=>{let e=chrome.runtime.lastError;e&&console.error("chrome.runtime.lastError in chrome.storage.local.set:",e),r(t)})})}function c(e){return new Promise(t=>{chrome.storage.local.get(e,r=>{let n=chrome.runtime.lastError;n&&console.error("chrome.runtime.lastError in chrome.storage.local.get:",n),t(r[e])})})}function l(e){return new Promise(t=>{chrome.storage.local.remove(e,()=>{let e=chrome.runtime.lastError;e&&console.error("chrome.runtime.lastError in chrome.storage.local.remove:",e),t()})})}function u(e){return new Promise(t=>{chrome.storage.local.remove(e,()=>{let e=chrome.runtime.lastError;e&&console.error("chrome.runtime.lastError in chrome.storage.local.remove:",e),t()})}).catch(async()=>{for(let t of e)await l(t)})}r.d(t,{lc:()=>d});class d{prefix;useCache=!1;constructor(e){this.prefix=e,e.endsWith(":")||(this.prefix+=":")}enableCache(){this.useCache=!0}joinKey(e){return this.prefix+e}async _save(e,t){return(e=this.joinKey(e),this.useCache)?o(e,t):a(e,t)}get(e){if(e=this.joinKey(e),this.useCache){var t;return t=e,s().then(e=>e[t]?Object.assign({},e[t]):e[t])}return c(e)}gets(e){return(e=e.map(e=>this.joinKey(e)),this.useCache)?s().then(t=>e.map(e=>t[e]?Object.assign({},t[e]):t[e])):new Promise(t=>{chrome.storage.local.get(e,r=>{let n=chrome.runtime.lastError;n&&console.error("chrome.runtime.lastError in chrome.storage.local.get:",n),t(e.map(e=>r[e]))})})}getRecord(e){return(e=e.map(e=>this.joinKey(e)),this.useCache)?s().then(t=>{let r={};for(let n of e)t[n]?r[n]=Object.assign({},t[n]):r[n]=t[n];return r}):new Promise(t=>{chrome.storage.local.get(e,e=>{let r=chrome.runtime.lastError;r&&console.error("chrome.runtime.lastError in chrome.storage.local.get:",r),t(e)})})}filter(e,t){let r=[];for(let n in e)n.startsWith(this.prefix)&&(!t||t(n,e[n]))&&r.push(e[n]);return r}async find(e){return this.useCache?s().then(t=>this.filter(t,e).map(e=>e?Object.assign({},e):e)):new Promise(t=>{chrome.storage.local.get(r=>{let n=chrome.runtime.lastError;n&&console.error("chrome.runtime.lastError in chrome.storage.local.get:",n),t(this.filter(r,e))})})}async findOne(e){return this.find(e).then(e=>{if(e.length>0)return e[0]})}delete(e){if(e=this.joinKey(e),this.useCache){var t;return Promise.all([(t=e,s().then(e=>{delete e[t]})),l(e)]).then(()=>void 0)}return l(e)}deletes(e){return(e=e.map(e=>this.joinKey(e)),this.useCache)?s().then(t=>{for(let r of e)delete t[r];return u(e)}):u(e)}update(e,t){return(e=this.joinKey(e),this.useCache)?s().then(r=>{let n=r[e];return!!n&&(Object.assign(n,t),o(e,n))}):c(e).then(r=>!!r&&(Object.assign(r,t),a(e,r)))}updates(e,t){let r;if(Array.isArray(e))for(let n of(r={},e))r[n]=t;else r=e;return this._doUpdates(r).then(t=>Array.isArray(e)?e.map(e=>t[e]):t)}async _doUpdates(e){let t,r=Object.keys(e),n=r.map(e=>this.joinKey(e));t=this.useCache?await s():await new Promise(e=>{chrome.storage.local.get(n,t=>{let r=chrome.runtime.lastError;r&&console.error("chrome.runtime.lastError in chrome.storage.local.get:",r),e(t)})});let i={},a={};for(let s=0;s<r.length;s++){let o=r[s],c=n[s],l=t[c];l?(Object.assign(l,e[o]),a[c]=l,i[o]=l):i[o]=!1}return Object.keys(a).length>0&&(this.useCache?await o(a):await new Promise(e=>{chrome.storage.local.set(a,()=>{let t=chrome.runtime.lastError;t&&console.error("chrome.runtime.lastError in chrome.storage.local.set:",t),e()})})),i}all(){return this.find()}}},50441(e,t,r){"use strict";r.d(t,{$Q:()=>i,Ey:()=>c,Fp:()=>s,OY:()=>o,Pk:()=>u,fn:()=>a,g0:()=>h,h8:()=>p,jo:()=>l,oU:()=>d});var n=r(71189);let i=1,s=2,o=3,a=1,c=2,l="running",u="complete",d="error";class h extends n.lc{scriptCodeDAO=new p;constructor(){super("script")}enableCache(){super.enableCache(),this.scriptCodeDAO.enableCache()}save(e){return super._save(e.uuid,e)}findByUUID(e){return this.get(e)}async getAndCode(e){let[t,r]=await Promise.all([this.get(e),this.scriptCodeDAO.get(e)]);if(t&&r)return Object.assign(t,r)}findByName(e){return this.findOne((t,r)=>r.name===e)}findByNameAndNamespace(e,t){return this.findOne((r,n)=>n.name===e&&(!t||n.namespace===t))}findByUUIDAndSubscribeUrl(e,t){return this.findOne((r,n)=>n.uuid===e&&n.subscribeUrl===t)}findByOriginAndSubscribeUrl(e,t){return this.findOne((r,n)=>n.origin===e&&n.subscribeUrl===t)}async searchExistingScript(e,t=!0){let r=e=>{if(e.startsWith("https://scriptcat.org/scripts/code/")&&e.endsWith(".js")){let t=e.indexOf("/",35),r=e.indexOf("/",t+1);if(t>0&&r<0){let r=e.indexOf(".",t+1);return e.substring(0,t+1)+"*"+e.substring(r)}}if(e.startsWith("https://update.greasyfork.org/scripts/")&&e.endsWith(".js")){let t=e.indexOf("/",38),r=e.indexOf("/",t+1);if(t>0&&r<0){let r=e.indexOf(".",t+1);return e.substring(0,t+1)+"*"+e.substring(r)}}if(e.startsWith("https://openuserjs.org/install/")&&e.endsWith(".js")){let t=e.indexOf("/",31),r=e.indexOf("/",t+1);if(t>0&&r<0){let r=e.indexOf(".",t+1);return e.substring(0,t+1)+"*"+e.substring(r)}}return e},n=(e,t)=>e&&t&&Array.isArray(e)&&Array.isArray(t)?e.length===t.length&&(e.length<2?e[0]===t[0]:new Set([...e,...t]).size===e.length):e===t,i=(e,t)=>!!n(e.metadata.author,t.metadata.author)&&!!n(e.metadata.copyright,t.metadata.copyright)&&!!n(e.metadata.license,t.metadata.license)&&!!n(e.metadata.grant,t.metadata.grant)&&!!n(e.metadata.connect,t.metadata.connect)&&!!n(e.metadata.match,t.metadata.match)&&!!n(e.metadata.include,t.metadata.include)&&!0,{metadata:s,origin:o}=e;if(!o||s?.updateurl?.[0]||s?.downloadurl?.[0])if(!(o&&(s?.updateurl?.[0]||s?.downloadurl?.[0])))return[];else{let n=r(o),a=r(s?.updateurl?.[0]||""),c=r(s?.downloadurl?.[0]||"");return this.find((s,o)=>{if(!o.origin||n!==r(o.origin))return!1;let l=r(o.metadata?.updateurl?.[0]||""),u=r(o.metadata?.downloadurl?.[0]||"");return a===l&&c===u&&(!t||!!i(e,o))})}{let n=r(o);return this.find((s,o)=>!!o.origin&&n===r(o.origin)&&(!t||!!i(e,o)))}}}class p extends n.lc{constructor(){super("scriptCode")}findByUUID(e){return this.get(e)}save(e){return super._save(e.uuid,e)}}},41329(e,t,r){"use strict";r.d(t,{T:()=>s,k:()=>i});var n=r(71189);let i=/^6(44|905)$/.test(r.j)?{enable:1,disable:2}:null;class s extends n.lc{constructor(){super("subscribe")}save(e){return super._save(e.url,e)}}},45868(e,t,r){"use strict";r.d(t,{$D:()=>d,CP:()=>u,Ro:()=>m,SL:()=>a,XW:()=>g,bx:()=>s,ic:()=>l,iw:()=>p,rp:()=>c,vz:()=>o,y$:()=>h});var n=r(10108),i=r(74310);class s extends n.Kj{constructor(e){super(e,"serviceWorker")}preparationOffscreen(){return this.do("preparationOffscreen")}}class o extends n.Kj{constructor(e){super(e,"serviceWorker/script")}getAllScripts(){return this.doThrow("getAllScripts")}getInstallInfo(e){return this.do("getInstallInfo",e)}install(e){return e.upsertBy||(e.upsertBy="user"),this.doThrow("install",{...e})}deletes(e){return this.do("deletes",e)}enable(e,t){return this.do("enable",{uuid:e,enable:t})}enables(e,t){return this.do("enables",{uuids:e,enable:t})}info(e){return this.doThrow("fetchInfo",e)}getFilterResult(e){return this.do("getFilterResult",e)}getScriptRunResourceByUUID(e){return this.doThrow("getScriptRunResourceByUUID",e)}excludeUrl(e,t,r){return this.do("excludeUrl",{uuid:e,excludePattern:t,remove:r})}resetMatch(e,t){return this.do("resetMatch",{uuid:e,match:t})}resetExclude(e,t){return this.do("resetExclude",{uuid:e,exclude:t})}requestCheckUpdate(e){return this.do("requestCheckUpdate",e)}sortScript(e){return this.do("sortScript",e)}pinToTop(e){return this.do("pinToTop",e)}importByUrl(e){return this.doThrow("importByUrl",e)}installByCode(e,t,r="user"){return this.do("installByCode",{uuid:e,code:t,upsertBy:r})}setCheckUpdateUrl(e,t,r){return this.do("setCheckUpdateUrl",{uuid:e,checkUpdate:t,checkUpdateUrl:r})}updateMetadata(e,t,r){return this.do("updateMetadata",{uuid:e,key:t,value:r})}async getBatchUpdateRecordLite(e){return this.do("getBatchUpdateRecordLite",e)}async fetchCheckUpdateStatus(){return this.do("fetchCheckUpdateStatus")}async sendUpdatePageOpened(){return this.do("sendUpdatePageOpened")}async batchUpdateListAction(e){return this.do("batchUpdateListAction",e)}async openUpdatePageByUUID(e){return this.do("openUpdatePageByUUID",e)}async openBatchUpdatePage(e){return this.do("openBatchUpdatePage",e)}async checkScriptUpdate(e){return this.do("checkScriptUpdate",e)}}class a extends n.Kj{constructor(e){super(e,"serviceWorker/resource")}getScriptResources(e){return this.doThrow("getScriptResources",e)}deleteResource(e){return this.do("deleteResource",e)}}class c extends n.Kj{constructor(e){super(e,"serviceWorker/value")}getScriptValue(e){return this.doThrow("getScriptValue",e)}setScriptValue({uuid:e,key:t,value:r,ts:n}){let s=[[t,(0,i._8)(r)]];return this.do("setScriptValues",{uuid:e,keyValuePairs:s,ts:n})}setScriptValues(e){return this.do("setScriptValues",e)}}class l extends n.Kj{constructor(e){super(e,"serviceWorker/runtime")}runScript(e){return this.do("runScript",e)}stopScript(e){return this.do("stopScript",e)}pageLoad(){return this.doThrow("pageLoad")}scriptLoad(e,t){return this.do("scriptLoad",{flag:e,uuid:t})}}class u extends n.Kj{constructor(e){super(e,"serviceWorker/popup")}getPopupData(e){return this.doThrow("getPopupData",e)}menuClick(e,t,r){return this.do("menuClick",{uuid:e,menus:t,inputValue:r})}}class d extends n.Kj{constructor(e){super(e,"serviceWorker/runtime/permission")}confirm(e,t){return this.do("confirm",{uuid:e,userConfirm:t})}getPermissionInfo(e){return this.doThrow("getInfo",e)}deletePermission(e,t,r){return this.do("deletePermission",{uuid:e,permission:t,permissionValue:r})}getScriptPermissions(e){return this.doThrow("getScriptPermissions",e)}addPermission(e){return this.do("addPermission",e)}updatePermission(e){return this.do("updatePermission",e)}resetPermission(e){return this.do("resetPermission",e)}}class h extends n.Kj{constructor(e){super(e,"serviceWorker/synchronize")}export(e){return this.do("export",e)}backupToCloud(e,t){return this.do("backupToCloud",{type:e,params:t})}importResources(e,t,r,n){return this.do("importResources",{uuid:e,requires:t,resources:r,requiresCss:n})}}class p extends n.Kj{constructor(e){super(e,"serviceWorker/subscribe")}install(e){return this.do("install",{subscribe:e})}delete(e){return this.do("delete",{url:e})}checkUpdate(e){return this.do("checkUpdate",{url:e})}enable(e,t){return this.do("enable",{url:e,enable:t})}}class g extends n.Kj{constructor(e){super(e,"serviceWorker/system")}connectVSCode(e){return this.do("connectVSCode",e)}}class m extends n.Kj{constructor(e){super(e,"serviceWorker/agent")}installSkill(e){return this.do("installSkill",e)}removeSkill(e){return this.do("removeSkill",e)}refreshSkill(e){return this.doThrow("refreshSkill",e)}setSkillEnabled(e,t){return this.doThrow("setSkillEnabled",{name:e,enabled:t})}prepareSkillInstall(e){return this.doThrow("prepareSkillInstall",e)}prepareSkillFromUrl(e){return this.doThrow("prepareSkillFromUrl",e)}getSkillInstallData(e){return this.doThrow("getSkillInstallData",e)}completeSkillInstall(e){return this.doThrow("completeSkillInstall",e)}cancelSkillInstall(e){return this.do("cancelSkillInstall",e)}checkForUpdates(){return this.doThrow("checkForUpdates")}updateSkill(e){return this.doThrow("updateSkill",e)}getSkillConfigValues(e){return this.doThrow("getSkillConfigValues",e)}saveSkillConfig(e){return this.doThrow("saveSkillConfig",e)}listModels(){return this.doThrow("listModels")}getModel(e){return this.do("getModel",e)}saveModel(e){return this.do("saveModel",e)}removeModel(e){return this.do("removeModel",e)}getDefaultModelId(){return this.doThrow("getDefaultModelId")}setDefaultModelId(e){return this.do("setDefaultModelId",e)}getSummaryModelId(){return this.do("getSummaryModelId").then(e=>e||"")}setSummaryModelId(e){return this.do("setSummaryModelId",e)}getSearchConfig(){return this.doThrow("getSearchConfig")}saveSearchConfig(e){return this.do("saveSearchConfig",e)}mcpApi(e){return this.doThrow("mcpApi",e)}}},97076(e,t,r){"use strict";if(r.d(t,{g:()=>u}),!/^(3295|5357)$/.test(r.j))var n=r(23232);if(!/^(3295|5357)$/.test(r.j))var i=r(85698);if(!/^(3295|5357)$/.test(r.j))var s=r(55286);if(!/^(3295|5357)$/.test(r.j))var o=r(79544);if(!/^(3295|5357)$/.test(r.j))var a=r(90179);if(!/^(3295|5357)$/.test(r.j))var c=r(31246);if(!/^(3295|5357)$/.test(r.j))var l=r(46767);function u(e){switch(e){case"en-US":default:return n.A;case"zh-CN":return i.A;case"zh-TW":return s.A;case"ja-JP":return o.A;case"de-DE":return a.A;case"vi-VN":return c.A;case"ru-RU":return l.A}}},12851(e,t,r){"use strict";let n;r.d(t,{Ay:()=>_,Ls:()=>M,MF:()=>b,NC:()=>w,W1:()=>S,ZA:()=>x,ig:()=>k,sg:()=>v,v2:()=>y});var i=r(55974),s=r(88944),o=r(15657),a=r.n(o),c=r(64895),l=r.n(c);if(3295!=r.j)var u=r(79833);if(3295!=r.j)var d=r(77387);if(3295!=r.j)var h=r(59447);if(3295!=r.j)var p=r(94911);if(3295!=r.j)var g=r(86673);if(3295!=r.j)var m=r(62826);if(3295!=r.j)var f=r(79982);r(70986),r(67588),r(75881),r(57645),r(32240),r(27222),r(27396),a().extend(l());let b="";function y(e,t){i.Ay.changeLanguage(e,t),a().locale(e.toLocaleLowerCase())}function w(e="en-US"){i.Ay.use(s.r9).init({fallbackLng:"en-US",lng:e,interpolation:{escapeValue:!1},resources:{"en-US":{title:"English",translation:u},"zh-CN":{title:"简体中文",translation:h},"zh-TW":{title:"繁体中文",translation:p},"ja-JP":{title:"日本語",translation:g},"de-DE":{title:"Deutsch",translation:m},"vi-VN":{title:"Tiếng Việt",translation:d},"ru-RU":{title:"Русский",translation:f}}}),e.startsWith("zh-")||(b="/en")}function v(e){let t=chrome.i18n.getUILanguage();w(globalThis.localStorage&&localStorage.language||t);let r=e=>{b=e.startsWith("zh-")?"":"/en",y(e)};e.getLanguage().then(e=>{n(e),r(e)}),e.addListener("language",r)}new Promise(e=>{n=e});let C=()=>`${i.Ay?.language?.toLowerCase()}`;function S(e){let t=C(),r=e.metadata[`name:${t}`];if(!r){let n=t.split("-")[0];r=e.metadata[`name:${n}`]}return r?r[0]:e.name}function x(e){let t=e.metadata,r=C(),n=t[`description:${r}`];if(!n){let e=r.split("-")[0];n=t[`description:${e}`]}return n?n[0]:t.description?.[0]||""}function M(){return C().startsWith("zh-")}function k(){return chrome.i18n.getAcceptLanguages().then(e=>{for(let t=0;t<e.length;t+=1){let r=e[t];if(i.Ay.hasResourceBundle(r,"translation"))return r}let t={};for(let e of i.Ay.languages){let r=e.split("-")[0];t[r]||(t[r]=[]),t[r].push(e)}for(let r=0;r<e.length;r+=1){let n=e[r].split("-")[0];if(t[n]&&t[n].length>0)return t[n][0]}return""})}let _=/^(3295|5357)$/.test(r.j)?null:i.Ay},24975(e,t,r){"use strict";r.d(t,{A:()=>d});var n=r(25172),i=r(75390),s=r(47112),o=r(64446),a=r(72029),c=r(7561),l=r(87609);c.CB.setEditorTheme=e=>i.EN.setTheme(e);let u=s.forwardRef(({id:e,className:t,code:r,diffCode:c,editable:u},d)=>{let[h,p]=(0,s.useState)(),[g,m]=(0,s.useState)(!1),[f,b]=(0,s.useState)(""),y=(0,s.useRef)(null);return(0,s.useImperativeHandle)(d,()=>({editor:h})),(0,s.useEffect)(()=>{(0,a.V)()},[]),(0,s.useEffect)(()=>{Promise.all([o.EO.getEslintConfig(),o.EO.getEnableEslint()]).then(([e,t])=>{b(e),m(t)})},[]),(0,s.useEffect)(()=>{let t,n,s;if(void 0===c||void 0===r||!y.current)return;let o=document.getElementById(e),a={folding:!0,foldingStrategy:"indentation",automaticLayout:!0,scrollbar:{alwaysConsumeMouseWheel:!1},overviewRulerBorder:!1,scrollBeyondLastLine:!1,glyphMargin:!0,unicodeHighlight:{ambiguousCharacters:!1},acceptSuggestionOnCommitCharacter:!0,acceptSuggestionOnEnter:"on",quickSuggestionsDelay:10,suggestOnTriggerCharacters:!0,tabCompletion:"off",suggest:{localityBonus:!0,preview:!0},suggestSelection:"first",wordBasedSuggestions:"off",parameterHints:{enabled:!0},quickSuggestions:{other:!0,comments:!0,strings:!0},fastScrollSensitivity:10,smoothScrolling:!0,inlineSuggest:{enabled:!0},guides:{indentation:!0},renderLineHighlightOnlyWhenFocus:!0,snippetSuggestions:"top",cursorBlinking:"phase",cursorSmoothCaretAnimation:"off",autoIndent:"advanced",wrappingIndent:"indent",wordSegmenterLocales:["ja","zh-CN","zh-Hant-TW"],renderLineHighlight:"gutter",renderWhitespace:"selection",renderControlCharacters:!0,dragAndDrop:!1,emptySelectionClipboard:!1,copyWithSyntaxHighlighting:!1,bracketPairColorization:{enabled:!0},mouseWheelZoom:!0,links:!0,accessibilitySupport:"off",largeFileOptimizations:!0,colorDecorators:!0};return c?(t=i.EN.createDiffEditor(o,{hideUnchangedRegions:{enabled:!0},enableSplitViewResizing:!1,renderSideBySide:!1,readOnly:!0,diffWordWrap:"off",...a}),n=i.EN.createModel(c,"javascript"),s=i.EN.createModel(r,"javascript"),t.setModel({original:n,modified:s})):((t=i.EN.create(o,{language:"javascript",theme:"dark"===document.body.getAttribute("arco-theme")?"vs-dark":"vs",readOnly:!u,...a})).setValue(r),p(t)),()=>{t?.dispose(),n?.dispose(),s?.dispose()}},[e,r,c,u]),(0,s.useEffect)(()=>{if(!g||!h)return;let t=h.getModel();if(!t)return;let r=null,n=()=>{r&&clearTimeout(r),r=setTimeout(()=>{r=null,a.h.sendLinterMessage({code:t.getValue(),id:e,config:JSON.parse(f)})},500)};n();let s=t.onDidChangeContent(n),o=r=>{var n;let s,o;if(e!==r.id)return;i.EN.setModelMarkers(t,"ESLint",r.markers);let a=window.MonacoEnvironment?.eslintFixMap;a&&((0,l.Pt)(a,t),r.markers.forEach(e=>{if(e.fix){let r=(0,l.$u)(t,e.code.value,e);a.set(r,e.fix)}})),n=r.markers.map(e=>({startLineNumber:e.startLineNumber,endLineNumber:e.endLineNumber,severity:e.severity})),s={4:"icon-warn",8:"icon-error"},o=t.getAllDecorations().filter(e=>e.options.glyphMarginClassName&&Object.values(s).includes(e.options.glyphMarginClassName)),h.removeDecorations(o.map(e=>e.id)),h.createDecorationsCollection(n.map(({startLineNumber:e,endLineNumber:t,severity:r})=>({range:new i.Q6(e,1,t,1),options:{isWholeLine:!0,glyphMarginClassName:s[r]}})))};return a.h.hookAddListener("message",o),()=>{r&&(clearTimeout(r),r=null),s.dispose();let e=window.MonacoEnvironment?.eslintFixMap;e&&(0,l.Pt)(e,t),a.h.hookRemoveListener("message",o)}},[h,g,f,e]),(0,n.jsx)("div",{id:e,className:t,ref:y})});u.displayName="CodeEditor";let d=/^6(44|905)$/.test(r.j)?u:null},70772(e,t,r){"use strict";r.d(t,{A:()=>W});var n=r(25172);if(!/^(3295|5357|5788)$/.test(r.j))var i=r(97653);if(!/^(3295|5357|5788)$/.test(r.j))var s=r(4971);if(!/^(3295|5357|5788)$/.test(r.j))var o=r(76624);if(!/^(3295|5357|5788)$/.test(r.j))var a=r(99874);if(!/^(3295|5357|5788)$/.test(r.j))var c=r(20529);if(!/^(3295|5357|5788)$/.test(r.j))var l=r(86265);if(!/^(3295|5357|5788)$/.test(r.j))var u=r(35313);if(!/^(3295|5357|5788)$/.test(r.j))var d=r(49268);if(!/^(3295|5357|5788)$/.test(r.j))var h=r(32354);if(!/^(3295|5357|5788)$/.test(r.j))var p=r(19894);if(!/^(3295|5357|5788)$/.test(r.j))var g=r(49281);if(!/^(3295|5357|5788)$/.test(r.j))var m=r(44892);if(!/^(3295|5357|5788)$/.test(r.j))var f=r(37472);if(!/^(3295|5357|5788)$/.test(r.j))var b=r(59720);if(!/^(3295|5357|5788)$/.test(r.j))var y=r(41212);if(!/^(3295|5357|5788)$/.test(r.j))var w=r(71471);if(!/^(3295|5357|5788)$/.test(r.j))var v=r(22484);if(!/^(3295|5357|5788)$/.test(r.j))var C=r(8024);if(!/^(3295|5357|5788)$/.test(r.j))var S=r(70454);var x=r(47112),M=r(88944);if(!/^(3295|5357|5788)$/.test(r.j))var k=r(7561);if(!/^(3295|5357|5788)$/.test(r.j))var _=r(18702);if(!/^(3295|5357|5788)$/.test(r.j))var L=r(51618);var T=r(34900);if(!/^(3295|5357|5788)$/.test(r.j))var A=r(64446);if(!/^(3295|5357|5788)$/.test(r.j))var j=r(12851);if(!/^(3295|5357|5788)$/.test(r.j))var G=r(97076);if(!/^(3295|5357|5788)$/.test(r.j))var U=r(96940);if(!/^(3295|5357|5788)$/.test(r.j))var E=r(35162);if(!/^(3295|5357|5788)$/.test(r.j))var R=r(76483);if(!/^(3295|5357|5788)$/.test(r.j))var I=r(53278);if(!/^(3295|5357|5788)$/.test(r.j))var P=r(41994);if(!/^(3295|5357|5788)$/.test(r.j))var D=r(80848);let N=async e=>{try{let{hostname:t,pathname:r}=new URL(e.replace(/\/$/,""));if(!("scriptcat.org"===t&&/script-show-page\/\d+$/.test(r)))return e;{let e=r.match(/\d+$/)[0],{code:t,data:n,msg:i}=await fetch(`https://scriptcat.org/api/v2/scripts/${e}`).then(e=>e.json()).then(e=>e);if(0!==t)return{success:!1,msg:i};{let t=n.name;return`https://scriptcat.org/scripts/code/${e}/${t}.user.js`}}}catch{return e}},$=async e=>{let t=new TextEncoder().encode(e);return crypto.subtle.digest("SHA-1",t).then(e=>{let t=new Uint8Array(e),r="";for(let e=0;e<t.length;e++){let n=t[e];r+=`${n<16?"0":""}${n.toString(16)}`}return r})},O=async e=>{if(0==e.length)return;let t=await Promise.allSettled(e.map(async e=>{let t=await N(e);return t instanceof Object?await Promise.resolve(t):await L.fH.do("importByUrl",t)})),r={success:0,fail:0,msg:[]};return t.forEach(({value:e},t)=>{e.success?r.success++:(r.fail++,r.msg.push(`#${t+1}: ${e.msg}`))}),r},V=e=>(e=e.closest("button")?.parentNode||e,e=e.closest("span")?.parentNode||e,e=e.closest(".arco-form-item-control-children")?.parentNode||e,e=e.closest(".arco-collapse-item-content")?.parentNode||e,e=e.closest(".arco-card")?.parentNode||e,e=e.closest("aside")?.parentNode||e),z=x.memo(({active:e,text:t})=>e?(0,n.jsx)("div",{className:"sc-inset-0",style:{position:"absolute",zIndex:100,display:"flex",justifyContent:"center",alignItems:"center",color:"grey",fontSize:36,backdropFilter:"blur(4px)",background:"var(--color-fill-2)",opacity:.8},children:t}):null);z.displayName="DropzoneOverlay";let W=/^(3295|5357|5788)$/.test(r.j)?null:({children:e,className:t,pageName:r})=>{let[N,W]=i.A.useModal(),{colorThemeState:B,updateColorTheme:H}=(0,k.Us)(),F=(0,x.useRef)(null),[q,K]=(0,x.useState)(!1),[J,X]=(0,x.useState)(!1),{t:Y}=(0,M.Bd)(),Z=e=>{e&&N.info({title:Y("script_import_result"),content:(0,n.jsxs)(s.A,{direction:"vertical",style:{width:"100%"},children:[(0,n.jsx)("div",{style:{textAlign:"center"},children:(0,n.jsxs)(s.A,{size:"small",style:{fontSize:18},children:[(0,n.jsx)(m.A,{style:{color:"green"}}),e.success,"",(0,n.jsx)(f.A,{style:{color:"red"}}),e.fail]})}),e.msg.length>0&&(0,n.jsxs)(n.Fragment,{children:[(0,n.jsx)("b",{children:Y("failure_info")+":"}),e.msg]})]})})},Q=async e=>{let t=await O(e);t&&Z(t)},ee=async e=>{let t=new Uint8Array(await e.arrayBuffer()),r="";for(let e=0;e<t.length;e++)r+=String.fromCharCode(t[e]);let n=btoa(r),i=await L.r1.prepareSkillInstall(n);window.open(`/src/install.html?skill=${i}`,"_blank")},et=e=>{let t={success:0,fail:0,msg:[]};Promise.all(e.map(async e=>{try{if(R.Pm&&e.name.endsWith(".zip")){await ee(e),t.success++;return}let r=e.handle;if(!r)if(e instanceof FileSystemFileHandle)r=e;else if(e instanceof File){document.getElementById("import-local").value="";let r=new Blob([e],{type:"text/javascript"}),n=(0,P.xM)({blob:r,persistence:!1}),i=await L.fH.importByUrl(n);i.success?t.success++:(t.fail++,t.msg.push(...i.msg));return}else throw Error("Invalid Local File Access");let n=await r.getFile();if(!n.name||!n.size)throw Error("No Read Access Right for File");let i=await Promise.allSettled([n.text().then(e=>{if((0,U.jR)(e))return(0,U.jo)(e,`file:///*resp-check*/${n.name}`);if(R.Pm&&(0,E.r)(e))return{script:{}};throw Error("not a valid UserScript or SkillScript")}),$(`f=${n.name}
s=${n.size},m=${n.lastModified}`)]);if("rejected"===i[0].status||!i[0].value||"rejected"===i[1].status)throw Error(Y("script_import_failed"));let s=i[1].value;if(await (0,I.cC)(s,r),!await (0,P.uR)(`/src/install.html?file=${s}`))throw Error(Y("install_page_open_failed"));t.success++}catch(e){t.fail++,t.msg.push(e.message)}})).then(()=>{Z(t)})},{getRootProps:er,getInputProps:en,isDragActive:ei}=(0,T.VB)({accept:{"text/javascript":[".js"],"application/zip":[".zip"]},onDrop:et,noClick:!0,noKeyboard:!0});(0,x.useEffect)(()=>{document.body.classList.toggle("dragzone-active",ei)},[ei]);let es=(0,x.useMemo)(()=>[...Object.keys(j.Ay.store.data).map(e=>({key:e,title:j.Ay.store.data[e].title})),{key:"help",title:Y("help_translate")}],[Y]);(0,x.useEffect)(()=>{(0,j.ig)().then(e=>{e||X(!0)})},[]);let eo=async()=>{Q(F.current.dom.value.split(`
`).filter(e=>e)),K(!1)};return(0,n.jsx)(D.A,{parentNodeSelector:"#root",children:(0,n.jsxs)(o.Ay,{renderEmpty:()=>(0,n.jsx)(a.A,{description:Y("no_data")}),locale:(0,G.g)(j.Ay.language),componentConfig:{Select:{getPopupContainer:e=>V(e)}},getPopupContainer:e=>V(e.parentNode),children:[W,(0,n.jsxs)(c.A,{className:"tw-min-h-screen",children:[(0,n.jsxs)(c.A.Header,{style:{height:"50px",borderBottom:"1px solid var(--color-neutral-3)"},className:"tw-flex tw-items-center tw-justify-between tw-px-4",children:[(0,n.jsx)(i.A,{title:Y("import_link"),visible:q,onOk:eo,onCancel:()=>{K(!1)},children:(0,n.jsx)(l.A.TextArea,{ref:F,rows:8,placeholder:Y("import_script_placeholder"),defaultValue:"",onKeyDown:e=>{e.ctrlKey&&"Enter"===e.key&&(e.preventDefault(),eo())}})}),(0,n.jsxs)("div",{className:"tw-flex tw-flex-row tw-items-center",children:[(0,n.jsx)("img",{style:{height:"40px"},src:"/assets/logo.png",alt:"ScriptCat"}),(0,n.jsx)(u.A.Title,{heading:4,className:"!tw-m-0",children:"ScriptCat"})]}),(0,n.jsxs)(s.A,{size:"small",className:"action-tools",children:["options"===r&&(0,n.jsx)(d.A,{droplist:(0,n.jsxs)(h.A,{style:{maxHeight:"100%",width:"calc(100% + 10px)"},children:[(0,n.jsx)(h.A.Item,{children:(0,n.jsxs)("a",{href:"#/script/editor",children:[(0,n.jsx)(_.$lf,{})," ",Y("create_user_script")]})},"/script/editor"),(0,n.jsx)(h.A.Item,{children:(0,n.jsxs)("a",{href:"#/script/editor?template=background",children:[(0,n.jsx)(_.JVA,{})," ",Y("create_background_script")]})},"background"),(0,n.jsx)(h.A.Item,{children:(0,n.jsxs)("a",{href:"#/script/editor?template=crontab",children:[(0,n.jsx)(_.jcj,{})," ",Y("create_scheduled_script")]})},"crontab"),(0,n.jsxs)(h.A.Item,{onClick:()=>{"showOpenFilePicker"in window?window.showOpenFilePicker({multiple:!0,types:[{description:"JavaScript",accept:{"text/javascript":[".js"]}}]}).then(e=>{et(e)}):document.getElementById("import-local")?.click()},children:[(0,n.jsx)(_.z4K,{})," ",Y("import_by_local")]},"import_local"),(0,n.jsxs)(h.A.Item,{onClick:()=>{K(!0)},children:[(0,n.jsx)(b.A,{})," ",Y("import_link")]},"link")]}),position:"bl",children:(0,n.jsxs)(p.A,{type:"text",size:"small",style:{color:"var(--color-text-1)"},className:"!tw-text-size-sm",children:[(0,n.jsx)(_.ZLe,{})," ",Y("create_script")," ",(0,n.jsx)(y.A,{})]})}),(0,n.jsx)(d.A,{droplist:(0,n.jsxs)(h.A,{onClickMenuItem:e=>{H(e)},selectedKeys:[B],children:[(0,n.jsxs)(h.A.Item,{children:[(0,n.jsx)(w.A,{})," ",Y("light")]},"light"),(0,n.jsxs)(h.A.Item,{children:[(0,n.jsx)(v.A,{})," ",Y("dark")]},"dark"),(0,n.jsxs)(h.A.Item,{children:[(0,n.jsx)(C.A,{})," ",Y("system_follow")]},"auto")]}),position:"bl",children:(0,n.jsx)(p.A,{type:"text",size:"small",icon:(0,n.jsxs)(n.Fragment,{children:["auto"===B&&(0,n.jsx)(C.A,{}),"light"===B&&(0,n.jsx)(w.A,{}),"dark"===B&&(0,n.jsx)(v.A,{})]}),style:{color:"var(--color-text-1)"},className:"!tw-text-lg"})}),J&&(0,n.jsx)(d.A,{droplist:(0,n.jsx)(h.A,{children:es.map(e=>(0,n.jsx)(h.A.Item,{onClick:()=>{"help"===e.key?window.open("https://github.com/scriptscat/scriptcat/discussions/531","_blank"):(A.EO.setLanguage(e.key),g.A.success(Y("language_change_tip",{lng:e.key})))},children:e.title},e.key))}),children:(0,n.jsx)(p.A,{type:"text",size:"small",iconOnly:!0,icon:(0,n.jsx)(S.A,{}),style:{color:"var(--color-text-1)"},className:"!tw-text-lg"})})]})]}),(0,n.jsxs)(c.A,{className:`tw-bottom-0 tw-w-full ${t}`,style:{background:"var(--color-fill-2)"},...er({}),children:[(0,n.jsx)("input",{id:"import-local",...en({style:{display:"none"}})}),(0,n.jsx)(z,{active:ei,text:Y("drag_script_here_to_upload")}),e]})]})]})})}},80848(e,t,r){"use strict";r.d(t,{A:()=>s});var n=r(25172);let i=e=>{e.target.closest(".monaco-editor")?e.preventDefault():e.stopPropagation()};function s({children:e,parentNodeSelector:t}){var r;let o;return r=document.querySelector(t),o={capture:!1,passive:!1,once:!1},r?.removeEventListener("wheel",i,o),r?.addEventListener("wheel",i,o),(0,n.jsx)(n.Fragment,{children:e})}},30132(e,t,r){"use strict";r.d(t,{ON:()=>f,Q3:()=>b,R7:()=>y,e8:()=>w});var n=r(25172),i=r(47112);if(644==r.j)var s=r(19894);if(644==r.j)var o=r(82059);if(644==r.j)var a=r(4971);if(/^(5788|644|6905)$/.test(r.j))var c=r(59559);if(644==r.j)var l=r(22491);if(644==r.j)var u=r(35059);if(644==r.j)var d=r(14589);if(644==r.j)var h=r(69726);var p=r(88944);if(644==r.j)var g=r(64446);if(644==r.j)var m=r(41994);function f({script:e}){let t,{t:r}=(0,p.Bd)(),i=[];return(e.metadata.homepageurl||(t=function(e){try{if(e.includes("scriptcat.org")){let t=e.split("/")[5];return(0,n.jsx)(s.A,{type:"text",iconOnly:!0,size:"small",target:"_blank",href:`https://scriptcat.org/script-show-page/${t}`,children:(0,n.jsx)("img",{width:16,height:16,src:"/assets/logo.png",alt:""})})}if(e.includes("greasyfork.org")){let t=e.split("/")[4];return(0,n.jsx)(s.A,{type:"text",iconOnly:!0,size:"small",target:"_blank",href:`https://greasyfork.org/scripts/${t}`,children:(0,n.jsx)("img",{width:16,height:16,src:"/assets/logo/gf.png",alt:""})})}if(e.includes("raw.githubusercontent.com")||e.includes("github.com")){let t=`${e.split("/")[3]}/${e.split("/")[4]}`;return(0,n.jsx)(s.A,{type:"text",iconOnly:!0,size:"small",target:"_blank",href:`https://github.com/${t}`,style:{color:"var(--color-text-1)"},icon:(0,n.jsx)(l.A,{})})}}catch(e){console.error(e)}}(e.downloadUrl||"")),t&&i.push((0,n.jsx)(o.A,{content:r("homepage"),children:t})),e.metadata.homepage&&i.push((0,n.jsx)(o.A,{content:r("homepage"),children:(0,n.jsx)(s.A,{type:"text",iconOnly:!0,icon:(0,n.jsx)(u.A,{}),size:"small",href:e.metadata.homepage[0],target:"_blank"})})),e.metadata.homepageurl&&i.push((0,n.jsx)(o.A,{content:r("homepage"),children:(0,n.jsx)(s.A,{type:"text",iconOnly:!0,icon:(0,n.jsx)(u.A,{}),size:"small",href:e.metadata.homepageurl[0],target:"_blank"})})),e.metadata.website&&i.push((0,n.jsx)(o.A,{content:r("script_website"),children:(0,n.jsx)(s.A,{type:"text",iconOnly:!0,icon:(0,n.jsx)(u.A,{}),size:"small",href:e.metadata.website[0],target:"_blank"})})),e.metadata.source&&i.push((0,n.jsx)(o.A,{content:r("script_source"),children:(0,n.jsx)(s.A,{type:"text",iconOnly:!0,icon:(0,n.jsx)(d.A,{}),size:"small",href:e.metadata.source[0],target:"_blank"})})),e.metadata.supporturl&&i.push((0,n.jsx)(o.A,{content:r("bug_feedback_script_support"),children:(0,n.jsx)(s.A,{type:"text",iconOnly:!0,icon:(0,n.jsx)(h.A,{}),size:"small",href:e.metadata.supporturl[0],target:"_blank"})})),0===i.length)?null:(0,n.jsx)(a.A,{size:"mini",children:i.map((e,t)=>(0,n.jsx)("i",{children:e},t))})}function b({script:e,size:t=32,style:r}){let[s,o]=(0,i.useState)(!1);(r=r||{}).display=r.display||"inline-block",r.marginRight=r.marginRight||"8px",r.backgroundColor=r.backgroundColor||"unset";let a=e.metadata,[l]=a.icon||a.iconurl||a.icon64||a.icon64url||[];return l&&!s?(0,n.jsx)(c.A,{size:t||32,shape:"square",style:r,children:(0,n.jsx)("img",{src:l,alt:e?.name,onError:()=>o(!0)})}):(0,n.jsx)(n.Fragment,{})}function y(e){let[t,r]=(0,i.useState)(()=>{let t=`default${(0,m.Cb)(e)}`,n=g.EO[t],i="function"==typeof n?n():void 0;return Promise.resolve(g.EO.get(e)).then(e=>r(e)),i}),n=(0,i.useRef)(t=>{void 0===t?r(t=>(g.EO.set(e,t),t)):(g.EO.set(e,t),r(t))}).current;return(0,i.useEffect)(()=>g.EO.addListener(e,e=>{r(e)}),[e]),[t,r,n]}function w(e){if(!e)return"gray";let t=["red","orangered","orange","gold","lime","green","cyan","arcoblue","purple","pinkpurple","magenta","gray"],r=5381;for(let t=0,n=e.length;t<n;t++)r=33*r^e.charCodeAt(t);let n=(r>>>=0)%t.length;return t[n]}},7561(e,t,r){"use strict";r.d(t,{CB:()=>a,Dv:()=>d,Us:()=>h});var n=r(25172),i=r(47112);if(!/^(3295|5357)$/.test(r.j))var s=r(64446);if(!/^(3295|5357)$/.test(r.j))var o=r(12097);let a=/^(3295|5357)$/.test(r.j)?null:{setEditorTheme:null},c=/^(3295|5357)$/.test(r.j)?null:(0,i.createContext)(void 0),l=!1,u=e=>{switch("dark"!==e&&"light"!==e?(e=window.matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light",l=!0):l=!1,e){case"dark":document.documentElement.classList.add("dark"),document.body.setAttribute("arco-theme","dark"),a.setEditorTheme?.("vs-dark");break;case"light":document.documentElement.classList.remove("dark"),document.body.removeAttribute("arco-theme"),a.setEditorTheme?.("vs")}},d=({children:e})=>{let[t,r]=(0,i.useState)(()=>(u(localStorage.lightMode),window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change",()=>{l&&u("auto")}),localStorage.lightMode||"auto")),[a,d]=(0,i.useState)(!1);return(0,i.useEffect)(()=>{let e=new o.b;return e.append((0,s.o)("onColorThemeUpdated",{onColorThemeUpdated({theme:e}){u(e),r(e)}}.onColorThemeUpdated)),e.unhook},[]),(0,n.jsx)(c.Provider,{value:{colorThemeState:t,updateColorTheme:e=>{localStorage.lightMode=e,s.JD.publish("onColorThemeUpdated",{theme:e})},setGuideMode:d,guideMode:a},children:e})};function h(){let e=(0,i.useContext)(c);if(!e)throw Error("useAppContext must be used within an AppProvider");return e}},64446(e,t,r){"use strict";r.d(t,{EO:()=>l,JD:()=>c,iU:()=>u,o:()=>d});var n=r(87424),i=r(98456),s=r(75918),o=r(12851),a=r(45868);let c=new n.j,l=new i.GL(c),u=new s.Dz;new a.XW(u);let d=(e,t)=>c.subscribe(e,e=>{let r=e?.myMessage||e;"object"==typeof r&&t(r)});(0,o.sg)(l)},79434(e,t,r){"use strict";r.d(t,{A:()=>n});class n{prefix;storage;constructor(e,t){this.prefix=`${e}_`,this.storage=t?chrome.storage.sync:chrome.storage.local}buildKey(e){return this.prefix+e}get(e){return new Promise(t=>{e=this.buildKey(e),this.storage.get(e,r=>{t(r&&r[e])})})}set(e,t){return new Promise(r=>{let n={};n[this.buildKey(e)]=t,this.storage.set(n,()=>r())})}remove(e){return new Promise(t=>{this.storage.remove(this.buildKey(e),()=>t())})}removeAll(){return new Promise(e=>{this.storage.clear(()=>e())})}keys(){return new Promise(e=>{let t={},r=this.buildKey("");this.storage.get(n=>{if(!n)return e(t);for(let e of Object.keys(n))e.startsWith(r)&&(t[e.substring(r.length)]=n[e]);return e(t)})})}}},98456(e,t,r){"use strict";if(r.d(t,{GF:()=>h,GL:()=>p,Pm:()=>f}),!/^(3295|5357)$/.test(r.j))var n=r(79434);if(!/^(3295|5357)$/.test(r.j))var i=r(94930);if(!/^(3295|5357)$/.test(r.j))var s=r(87769);if(!/^(3295|5357)$/.test(r.j))var o=r(12851);if(!/^(3295|5357)$/.test(r.j))var a=r(76483);if(!/^(3295|5357)$/.test(r.j))var c=r(76729);if(!/^(3295|5357)$/.test(r.j))var l=r(41994);var u=r(80413);if(!/^(3295|5357)$/.test(r.j))var d=r(60206);let h="systemConfigChange";class p{mq;cache=new Map;syncStorage=new n.A("system",!0);localStorage=new n.A("system",!1);isLocalKey(e){return d.n.has(e)}getStorage(e){return this.isLocalKey(e)?this.localStorage:this.syncStorage}EE=new u.A;constructor(e){this.mq=e,this.mq.subscribe(h,({key:e,value:t,prev:r})=>{this.cache.set(e,t),this.EE.emit(e,t,r)})}addListener(e,t){return this.EE.on(e,t),this.EE.off.bind(this.EE,e,t)}watch(e,t){return this.get(e).then(e=>{t(e,void 0)}),this.addListener(e,t)}resolveDefault(e){return e?.asyncValue?.()||e}async transferSyncToLocal(e,t){let r=await this.syncStorage.get(e);return void 0===r?(this.cache.set(e,void 0),this.resolveDefault(t)):(await this.syncStorage.remove(e),await this.localStorage.set(e,r),this.cache.set(e,r),r)}_get(e,t){if(this.cache.has(e)){let r=this.cache.get(e);return Promise.resolve(void 0===r?this.resolveDefault(t):r)}return this.getStorage(e).get(e).then(r=>void 0!==r?(this.cache.set(e,r),r):this.isLocalKey(e)?this.transferSyncToLocal(e,t):(this.cache.set(e,r),this.resolveDefault(t)))}get(e){let t=`get${(0,l.Cb)(e)}`;if("function"==typeof this[t])return this[t]();throw Error(`Method ${t} does not exist on SystemConfig`)}set(e,t){let r=`set${(0,l.Cb)(e)}`;if("function"==typeof this[r])this[r](t);else throw Error(`Method ${r} does not exist on SystemConfig`)}_set(e,t){let r,n=this.cache.get(e),i=this.getStorage(e);void 0===t?(this.cache.delete(e),r=i.remove(e)):(this.cache.set(e,t),r=i.set(e,t)),r.then(()=>{this.mq.publish(h,{key:e,value:t,prev:n})})}defaultCheckScriptUpdateCycle(){return 86400}getCheckScriptUpdateCycle(){return this._get("check_script_update_cycle",this.defaultCheckScriptUpdateCycle())}setCheckScriptUpdateCycle(e){this._set("check_script_update_cycle",e)}getSilenceUpdateScript(){return this._get("silence_update_script",!1)}setSilenceUpdateScript(e){this._set("silence_update_script",e)}getEnableAutoSync(){return this._get("enable_auto_sync",!0)}setEnableAutoSync(e){this._set("enable_auto_sync",e)}getUpdateDisableScript(){return this._get("update_disable_script",!0)}setUpdateDisableScript(e){this._set("update_disable_script",e)}getVscodeUrl(){return this._get("vscode_url","ws://localhost:8642")}setVscodeUrl(e){this._set("vscode_url",e)}getVscodeReconnect(){return this._get("vscode_reconnect",!1)}setVscodeReconnect(e){this._set("vscode_reconnect",e)}defaultBackup(){return{filesystem:"webdav",params:{}}}getBackup(){return this._get("backup",this.defaultBackup())}setBackup(e){this._set("backup",e)}defaultCloudSync(){return{enable:!1,syncDelete:!1,syncStatus:!0,filesystem:"webdav",params:{}}}getCloudSync(){return this._get("cloud_sync",this.defaultCloudSync())}setCloudSync(e){this._set("cloud_sync",e)}defaultCatFileStorage(){return{status:"unset",filesystem:"webdav",params:{}}}getCatFileStorage(){return this._get("cat_file_storage",this.defaultCatFileStorage())}setCatFileStorage(e){this._set("cat_file_storage",e)}getEnableEslint(){return this._get("enable_eslint",!0)}setEnableEslint(e){this._set("enable_eslint",e)}getEslintConfig(){return this._get("eslint_config",i.s)}setEslintConfig(e){return""===e?void this._set("eslint_config",i.s):(JSON.parse(e),this._set("eslint_config",e))}getEditorConfig(){return this._get("editor_config",s.s)}setEditorConfig(e){return""===e?void this._set("editor_config",s.s):(JSON.parse(e),this._set("editor_config",e))}getEditorTypeDefinition(){return localStorage.getItem("editor_type_definition")||c}setEditorTypeDefinition(e){""===e?delete localStorage.editor_type_definition:localStorage.setItem("editor_type_definition",e)}getLogCleanCycle(){return this._get("log_clean_cycle",7)}setLogCleanCycle(e){this._set("log_clean_cycle",e)}getScriptListColumnWidth(){return this._get("script_list_column_width",{})}setScriptListColumnWidth(e){this._set("script_list_column_width",e)}defaultMenuExpandNum(){return 5}getMenuExpandNum(){return this._get("menu_expand_num",this.defaultMenuExpandNum())}setMenuExpandNum(e){this._set("menu_expand_num",e)}async getLanguage(){if(globalThis.localStorage){let e=localStorage.getItem("language");if(e)return e}return this._get("language",{asyncValue:()=>(0,o.ig)().then(e=>e||chrome.i18n.getUILanguage())}).then(e=>(globalThis.localStorage&&localStorage.setItem("language",`${e}`),e))}setLanguage(e){this._set("language",e),globalThis.localStorage&&localStorage.setItem("language",e)}setCheckUpdate(e){this._set("check_update",{notice:e.notice,version:e.version,isRead:e.isRead})}async getCheckUpdate(e){let t=await this._get("check_update",{notice:"",isRead:!1,version:a.eg});return"function"==typeof e?.sanitizeHTML&&(t.notice=e.sanitizeHTML(t.notice)),t}setEnableScript(e){chrome.extension.inIncognitoContext?this._set("enable_script_incognito",e):this._set("enable_script",e)}async getEnableScript(){if(!chrome.extension.inIncognitoContext)return this._get("enable_script",!0);{let[e,t]=await Promise.all([this._get("enable_script",!0),this._get("enable_script_incognito",!0)]);return e&&t}}async getEnableScriptNormal(){return this._get("enable_script",!0)}async getEnableScriptIncognito(){return this._get("enable_script_incognito",!0)}setBlacklist(e){this._set("blacklist",e)}getBlacklist(){return this._get("blacklist","")}setBadgeNumberType(e){this._set("badge_number_type",e)}getBadgeNumberType(){return this._get("badge_number_type","script_count")}setBadgeBackgroundColor(e){this._set("badge_background_color",e)}getBadgeBackgroundColor(){return this._get("badge_background_color","#4e5969")}setBadgeTextColor(e){this._set("badge_text_color",e)}getBadgeTextColor(){return this._get("badge_text_color","#ffffff")}setScriptMenuDisplayType(e){this._set("script_menu_display_type",e)}getScriptMenuDisplayType(){return this._get("script_menu_display_type","all")}getFaviconService(){return this._get("favicon_service","scriptcat")}setFaviconService(e){return this._set("favicon_service",e)}}let g="",m=0,f=e=>(g||(g=((1213056*Math.random()|0)+466560).toString(36).toUpperCase()),e=e.replace(/@name\s+(New Userscript)[\r\n]/g,(e,t)=>e.replace(t,`${t} ${g}-${++m}`)))},60206(e,t,r){"use strict";r.d(t,{n:()=>n});let n=new Set(["cloud_sync","backup","cat_file_storage","vscode_url","vscode_reconnect","language","script_list_column_width","check_update","enable_script","enable_script_incognito"])},70143(e,t,r){"use strict";r.d(t,{e:()=>s});let n=/^(4259|6905|9518)$/.test(r.j)?null:{},i=async e=>{let t;for(;t=e.head;){let{task:r,resolve:n,reject:i}=t;t.task=t.resolve=t.reject=null;try{let e=await r();n(e)}catch(e){i(e)}e.head=t.next,t.next=null}e.tail=null},s=(e,t)=>new Promise((r,s)=>{let o=n[e]||(n[e]={head:null,tail:null}),a={task:t,resolve:r,reject:s,next:null};o.tail?(o.tail.next=a,o.tail=a):(o.head=a,o.tail=a,i(o))})},19883(e,t,r){"use strict";r.d(t,{nT:()=>a,xG:()=>c});var n=r(13932);if(!/^(3295|5788)$/.test(r.j))var i=r(55974);let s=new n.CronTime("* * * * *").sendAt().constructor,o=/^6(44|905)$/.test(r.j)?{1:{unit:"minute",format:"yyyy-MM-dd HH:mm:ss",label:"minute"},2:{unit:"hour",format:"yyyy-MM-dd HH:mm:ss",label:"hour"},3:{unit:"day",format:"yyyy-MM-dd",label:"day"},4:{unit:"month",format:"yyyy-MM",label:"month"},5:{unit:"week",format:"yyyy-MM-dd",label:"week"}}:null,a=(e,t=new Date)=>{try{let r=l(e,t),n=r.next.toFormat(r.format);return r.once?(0,i.t)(`cron_oncetype.${r.once}`,{next:n}):n}catch(t){return console.error(`nextTimeDisplay: Invalid cron expression "${e}"`,t),(0,i.t)("cron_invalid_expr")}},c=e=>{let t=e.trim().split(" "),r=+(5===t.length);if(t.length+r!==6)throw Error((0,i.t)("cron_invalid_expr"));let n=-1;for(let e=0;e<t.length;e++){let i=t[e];if(i.startsWith("once")){n=e+r,t[e]=i.slice(5,-1)||"*";break}}return{cronExpr:t.join(" "),oncePos:n}},l=(e,t=new Date)=>{let r,{cronExpr:a,oncePos:l}=c(e);try{r=new n.CronTime(a)}catch{throw Error((0,i.t)("cron_invalid_expr"))}let u=s.fromJSDate(t),d="yyyy-MM-dd HH:mm:ss",h="";if(l>=1&&l<=5){let e=o[l];h=e.label,d=e.format,u=(u=u.plus({[e.unit]:1}).startOf(e.unit)).minus({milliseconds:1})}return{next:r.getNextDateFrom(u),format:d,once:h}}},89991(e,t,r){"use strict";function n(e){return s(new Date(1e3*e),"YYYY-MM-DD HH:mm:ss")}r.d(t,{H:()=>n,U:()=>s});let i=/YYYY|MM|DD|HH|mm|ss/g;function s(e=new Date,t="YYYY-MM-DD HH:mm:ss"){return t.replace(i,t=>{switch(t){case"YYYY":return e.getFullYear().toString();case"MM":{let t=e.getMonth()+1;return t<10?"0"+t:t.toString()}case"DD":{let t=e.getDate();return t<10?"0"+t:t.toString()}case"HH":{let t=e.getHours();return t<10?"0"+t:t.toString()}case"mm":{let t=e.getMinutes();return t<10?"0"+t:t.toString()}case"ss":{let t=e.getSeconds();return t<10?"0"+t:t.toString()}}return t})}},94718(e,t,r){"use strict";r.d(t,{mj:()=>m});var n=r(55499),i=r.n(n);let s=(e,t=!0)=>{if(!(e instanceof Uint8Array))throw TypeError("utf32Bytes must be a Uint8Array");let r=e.byteLength;if(r%4!=0)throw RangeError("UTF-32 byte length must be a multiple of 4");let n=new DataView(e.buffer,e.byteOffset,r),i="",s=[];for(let e=0;e<r;e+=4){let r=n.getUint32(e,t);(0!==e||65279!==r)&&(s.push(r),s.length>=16384&&(i+=String.fromCodePoint(...s),s=[]))}return s.length&&(i+=String.fromCodePoint(...s)),i},o=(e,t)=>{let r=e.toLowerCase();return"utf-32le"===r?s(t,!0):"utf-32be"===r?s(t,!1):new TextDecoder(r).decode(t)},a=new Set(["utf-8","ascii","utf-16le","utf-16be","utf-32le","utf-32be"]),c=/^(3295|5357|5788)$/.test(r.j)?null:16384,l=/^(3295|5357|5788)$/.test(r.j)?null:262144,u=8,d=/^(3295|5357|5788)$/.test(r.j)?null:32768,h=/^(3295|5357|5788)$/.test(r.j)?null:131072,p=e=>(192&e)==128,g=(e,t,r,n)=>{let i=t.length;if(0===i)return;let s=Math.max(0,Math.min(r,i)),o=Math.max(s,Math.min(n,i));for(;s>0&&p(t[s]);)s--;for(;o<i&&p(t[o]);)o++;s>=o||e.some(([e,t])=>s>=e&&o<=t)||e.push([s,o])},m=async(e,t)=>{let r;if(0===(r=ArrayBuffer.isView(e)?new Uint8Array(e.buffer,e.byteOffset,e.byteLength):new Uint8Array(await e.arrayBuffer())).length)return"";let n=(e=>{if(!e)return"";let t=/charset\s*=\s*["']?([^"';\s]+)/i.exec(e);return t?t[1].toLowerCase():""})(t);if(n)try{return o(n,r)}catch(e){console.warn(`Invalid charset from Content-Type header: ${n}, error: ${e.message}`)}let s=239===r[0]&&187===r[1]&&191===r[2]?"utf-8":255===r[0]&&254===r[1]?0===r[2]&&0===r[3]?"utf-32le":"utf-16le":254===r[0]&&255===r[1]?"utf-16be":0===r[0]&&0===r[1]&&254===r[2]&&255===r[3]?"utf-32be":null;if(s)return o(s,r);let p=Math.min(r.length,c),m=function(e,t=e.length){if(t<64)return null;let r=[0,0,0,0];for(let n=0;n<t;n++)0===e[n]&&r[3&n]++;let n=r[0]+r[1]+r[2]+r[3];if(n<.07*t)return null;let i=n/t;if(e.length%4==0&&i>.54){let e=t/4,n=.65*e,i=.35*e;if(r[0]<i&&r[1]>n&&r[2]>n&&r[3]>n)return"utf-32le";if(r[0]>n&&r[1]>n&&r[2]>n&&r[3]<i)return"utf-32be"}if(e.length%2==0&&i>.1){let e=r[0]+r[2],t=r[1]+r[3];if(e>4.2*t)return"utf-16be";if(t>4.2*e)return"utf-16le";if(e>2.1*t&&i>.2)return"utf-16be";if(t>2.1*e&&i>.2)return"utf-16le"}return null}(r,p);if(m&&((e,t)=>{try{let r=t.subarray(0,Math.min(h,t.length)),n=o(e,r);return!(e=>{let t=0;for(let r=0;r<e.length;r++){let n=e.charCodeAt(r);if(65533===n||0===n)return!0;n<32&&9!==n&&10!==n&&13!==n&&t++}return t>Math.max(4,.02*e.length)})(n)}catch{return!1}})(m,r))try{return o(m,r)}catch{}let f="utf-8";try{(e=>{if(e.length<=l)return new TextDecoder("utf-8",{fatal:!0}).decode(e);let t=new TextDecoder("utf-8",{fatal:!0});for(let[r,n]of((e,t=c,r=u)=>{let n=e.length;if(n<=t)return[[0,n]];let i=[],s=n>>>1,o=t>>>1;g(i,e,0,t),g(i,e,Math.max(0,s-o),Math.min(n,s+o)),g(i,e,Math.max(0,n-t),n);let a=t;for(;i.length<r&&a<n;){let r=-1;for(let t=a;t<n;t++)if(e[t]>=128){r=t;break}if(r<0)break;let s=Math.max(0,r-o),c=Math.min(e.length,s+t);g(i,e,s,c),a=Math.max(r+t,c)}return i.sort((e,t)=>e[0]-t[0])})(e))t.decode(e.subarray(r,n))})(r)}catch{let e=(e=>{let t=new TextDecoder("utf-8").decode(e),r=0,n=0;for(let e=0;e<t.length;e++){let i=t.charCodeAt(e);65533===i?r++:i>127&&n++}return n>=4*r&&r>0&&r<=8?t:null})(r);if(null!==e)return e;f=(e=>{let t=(e=>{let t=e.length;if(t<=d)return e;let r=-1;for(let n=0;n<t;n++)if(e[n]>=128){r=n;break}if(r<0)return e.subarray(0,d);let n=Math.max(0,Math.min(r-8192,t-d));return e.subarray(n,n+d)})(e),r=i().analyse(t).sort((e,t)=>t.confidence-e.confidence),n=-1,s=[],c=1/0;for(let e of r){let r,i=e.name.toLowerCase();if(a.has(i))continue;try{r=o(i,t)}catch{}if(!r)continue;if(n<0){if((n=e.confidence)>90)return i}else if(n>70&&e.confidence<30)break;else if(n>50&&e.confidence<20)break;let l=new Set(r),u=l.size;!(u>c)&&(l.has("�")&&(u+=Math.max(r.split("�").length-1,1)),s.push({encoding:i,charLen:u}),u<c&&(c=u))}let l=s.find(e=>e.charLen===c);return l?.encoding||"windows-1252"})(r)}return o(f,r)}},53278(e,t,r){"use strict";r.d(t,{Vj:()=>a,cC:()=>o,fc:()=>c});var n=r(18075);class i extends n.Ay{handles;constructor(){super("filehandle-temp-dexie"),this.version(1).stores({handles:""}),this.handles=this.table("handles")}}let s=new i;async function o(e,t){await s.handles.put({handle:t,timestamp:Date.now()},e)}async function a(e){let t=await s.handles.get(e);if(t?.handle instanceof FileSystemFileHandle)return t.handle;throw Error("Handle not found or invalid")}async function c(e=9e5){let t=Date.now();await s.handles.filter(r=>t-r.timestamp>e).delete()}},12097(e,t,r){"use strict";r.d(t,{b:()=>n});class n{isMounted=!0;unhooks=[];append(...e){this.unhooks?.push(...e)}unhook=()=>{if(this.isMounted=!1,null!==this.unhooks){for(let e of this.unhooks)e();this.unhooks.length=0,this.unhooks=null}}}},74310(e,t,r){"use strict";r.d(t,{G2:()=>s,_8:()=>o});let n=[1],i=[2],s=e=>{switch(e[0]){case 1:return;case 2:return null;default:return e[1]}},o=e=>{switch(e){case void 0:return n;case null:return i;default:return[0,e]}}},87769(e,t,r){"use strict";r.d(t,{s:()=>n});let n=JSON.stringify({noSemanticValidation:!0,noSyntaxValidation:!1,onlyVisible:!1,allowNonTsExtensions:!0,allowJs:!0,checkJs:!0,noUnusedLocals:!1,noFallthroughCasesInSwitch:!1,noImplicitThis:!1,strict:!0},null,2)},87609(e,t,r){"use strict";r.d(t,{$u:()=>n,Pt:()=>i});let n=(e,t,r)=>{let n;return n=e.uri.toString(),`${n}|${t}|${r.startLineNumber}|${r.endLineNumber}|${r.startColumn}|${r.endColumn}`},i=(e,t)=>{let r=`${t.uri.toString()}|`;for(let t of e.keys())t.startsWith(r)&&e.delete(t)}},72029(e,t,r){"use strict";let n,i;r.d(t,{V:()=>F,h:()=>f});var s=r(64446),o=r(80413),a=r(75390),c=r(96082);let l={"zh-CN":{title:"简体中文",thisIsAUserScript:"一个用户脚本",undefinedPrompt:"未定义的提示符",quickfix:"修复 {0} 问题",addEslintDisableNextLine:"添加 eslint-disable-next-line 注释",addEslintDisable:"添加 eslint-disable 注释",declareGlobal:"将 '{0}' 声明为全局变量 (/* global */)",removeConnectWildcard:"移除 @connect 通配符，改为 {0}",replaceMatchTldWildcardWithInclude:"将 @match 顶级域名通配符改为 @include {0}",replaceIncludeWithMatch:"将 @include 改为 @match {0}",grantConflict:"@grant none 不能和 GM API 同时使用；请移除 none 或所有 GM API。",grantValuePrompts:{none:"不申请特殊 GM API 权限，脚本会以接近普通页面脚本的方式运行。",unsafeWindow:"访问页面自身的 window 对象，用于和网页原生脚本交互。",GM_getValue:"读取脚本持久化存储中的单个值。",GM_getValues:"批量读取脚本持久化存储中的多个值。",GM_setValue:"写入脚本持久化存储中的单个值。",GM_setValues:"批量写入脚本持久化存储中的多个值。",GM_deleteValue:"删除脚本持久化存储中的单个值。",GM_deleteValues:"批量删除脚本持久化存储中的多个值。",GM_listValues:"列出脚本持久化存储中的所有键名。",GM_addValueChangeListener:"监听脚本存储值的变化。",GM_removeValueChangeListener:"移除脚本存储值变化监听器。",GM_xmlhttpRequest:"发起跨域网络请求；请求目标通常需要配合 @connect 声明允许的域名。",GM_download:"下载文件。支持传入 URL 和文件名，或传入包含 url、name、headers、saveAs 等字段的详情对象，并返回可 abort 的句柄。",GM_openInTab:"打开新标签页，并可控制前后台打开等选项。",GM_closeInTab:"关闭由脚本打开或管理的标签页。",GM_getTab:"读取当前标签页关联的临时数据。",GM_saveTab:"保存当前标签页关联的临时数据。",GM_getTabs:"读取脚本保存的所有标签页临时数据。",GM_notification:"显示浏览器通知，并可处理点击、关闭等回调。",GM_closeNotification:"关闭指定的脚本通知。",GM_updateNotification:"更新指定的脚本通知内容。",GM_setClipboard:"写入系统剪贴板。",GM_registerMenuCommand:"注册脚本菜单命令。",GM_unregisterMenuCommand:"取消注册脚本菜单命令。",CAT_registerMenuInput:"ScriptCat 扩展 API：注册带输入框的脚本菜单命令。",CAT_unregisterMenuInput:"ScriptCat 扩展 API：取消注册带输入框的脚本菜单命令。",GM_addStyle:"向页面注入 CSS 样式。",GM_addElement:"向页面创建并插入元素。",GM_getResourceText:"读取 @resource 声明资源的文本内容。",GM_getResourceURL:"获取 @resource 声明资源的 URL。",GM_cookie:"访问 Cookie API，用于读取、写入或删除 Cookie。",CAT_fetchBlob:"ScriptCat 内部扩展 API：读取扩展侧可访问资源并返回 Blob。",CAT_fileStorage:"ScriptCat 扩展 API：访问脚本文件存储能力。",CAT_userConfig:"ScriptCat 扩展 API：访问脚本用户配置。",CAT_scriptLoaded:"ScriptCat 扩展 API：在 @early-start 场景下等待脚本完整加载完成。","window.close":"允许脚本调用 window.close()。","window.focus":"允许脚本调用 window.focus()。","window.onurlchange":"允许脚本监听 URL 变化事件。"},prompt:{name:"脚本名称",namespace:"脚本命名空间",copyright:"脚本的版权信息",license:"脚本的开源协议",version:"脚本版本",description:"脚本描述",icon:"脚本图标",iconURL:"脚本图标",defaulticon:"脚本图标",icon64:"64x64 大小的脚本图标",icon64URL:"64x64 大小的脚本图标",grant:"脚本特殊 Api 权限申请",author:"脚本作者","run-at":"脚本的运行时间<br>`document-start`：在前端匹配到网址后，以最快的速度注入脚本到页面中<br>`document-end`：DOM 加载完成后注入脚本，此时页面脚本和图像等资源可能仍在加载<br>`document-idle`：所有内容加载完成后注入脚本<br>`document-body`：脚本只会在页面中有 body 元素时才会注入","run-in":"脚本注入的环境",homepage:"脚本主页",homepageURL:"脚本主页",website:"脚本主页",background:"后台脚本",include:"脚本匹配 url 运行的页面",match:"脚本匹配 url 运行的页面",exclude:"脚本匹配 url 不运行的页面",connect:"获取网站的访问权限",resource:"引入资源文件",require:"引入外部 js 文件","require-css":"引入外部 css 文件",noframes:"表示脚本不运行在 `<frame>` 中",compatible:"用于在 GreasyFork 中显示脚本的兼容性支持","inject-into":"脚本注入环境<br>`content`：脚本注入到 content 环境<br>`page`：脚本注入到网页环境（默认）<br>注：SC 不支持以 CSP 判断是否需要脚本注入到 content 环境的 `inject-into: auto` 设计。","early-start":"配合 `run-at: document-start` 的声明，使用 `early-start` 可以比网页更快地加载并执行脚本，但存在一定性能问题与 GM API 使用限制。（SC 独有）",unwrap:"让用户脚本不经过沙箱封装，直接注入并运行在页面的原生全局作用域中。<br>脚本可直接访问和修改页面真实的全局变量，但将无法使用 GM.* 等用户脚本特权 API。<br>常用于需要与页面原生脚本深度交互或从普通页面脚本迁移的场景。",definition:"ScriptCat 特有功能：一个 `.d.ts` 文件的引用地址，能够自动补全编辑器的提示",antifeature:`与脚本市场有关，不受欢迎的功能需要加上此描述值
referral-link：该脚本会修改或重定向到作者的返佣链接
ads：该脚本会在访问的页面上插入广告
payment：该脚本需要付费才能够正常使用
miner：该脚本存在利用用户资源但不为用户产生收益或收益极其微弱的行为
membership：该脚本需要注册会员/关注公众号才能正常使用
tracking：该脚本会追踪你的用户信息`.replace(/\n/g,"<br>"),updateURL:"脚本检查更新的 url",downloadURL:"脚本更新的下载地址",supportURL:"支持站点、bug 反馈页面",source:"脚本源码页",scriptUrl:"订阅脚本中引用的用户脚本地址",storageName:"脚本值存储空间名称，用于让多个脚本共享同一个存储空间",tag:"脚本标签，多个标签可用逗号或空格分隔",cloudCat:"标记脚本支持导出为 CloudCat 云端脚本包",cloudServer:"脚本使用的 CloudCat 云端服务",exportValue:"导出为云端脚本时需要导出的脚本存储值",exportCookie:"导出为云端脚本时需要导出的 Cookie",crontab:`定时脚本 crontab 参考（不适用于云端脚本）
* * * * * * 每秒运行一次
* * * * * 每分钟运行一次
0 */6 * * * 每 6 小时的 0 分执行一次
15 */6 * * * 每 6 小时的 15 分执行一次
* once * * * 每小时运行一次
* * once * * 每天运行一次
* 10 once * * 每天 10:00-10:59 运行一次，若 10:04 已运行，本日 10:05-10:59 不再运行
* 1,3,5 once * * 每天 1/3/5 点运行一次，若 1 点已运行，当天 3、5 点不再运行
* */4 once * * 每隔 4 小时检测并运行一次，若 4 点已运行，当天 8/12/16/20/24 点不再运行
* 10-23 once * * 每天 10:00-23:59 运行一次，若 10:04 已运行，当日 10:05-23:59 不再运行
* once 13 * * 每个月 13 号的每小时运行一次
* once(9-17) * * * 每天 9 时至 17 时期间，每小时执行一次
0,30 once * * * 每小时在 0 分或 30 分中最早命中的那次执行，本小时不再重复
* * once(9-18) * * 每月 9 号至 18 号期间，每天执行一次
* * * * once(1-5) 每周一至周五期间，每周执行一次`.replace(/\n/g,"<br>")}},"en-US":{title:"English",thisIsAUserScript:"A user script",undefinedPrompt:"Undefined Prompt",quickfix:"Fix {0} Issue",addEslintDisableNextLine:"Add eslint-disable-next-line Comment",addEslintDisable:"Add eslint-disable Comment",declareGlobal:"Declare '{0}' as a global variable (/* global */)",removeConnectWildcard:"Remove @connect wildcard: {0}",replaceMatchTldWildcardWithInclude:"Replace @match TLD wildcard with @include {0}",replaceIncludeWithMatch:"Replace @include with @match {0}",grantConflict:"@grant none cannot be used with GM APIs. Remove none or all GM APIs.",grantValuePrompts:{none:"Request no special GM API permissions; the script runs more like a regular page script.",unsafeWindow:"Access the page's own window object for interaction with native page scripts.",GM_getValue:"Read one value from the script's persistent storage.",GM_getValues:"Read multiple values from the script's persistent storage.",GM_setValue:"Write one value to the script's persistent storage.",GM_setValues:"Write multiple values to the script's persistent storage.",GM_deleteValue:"Delete one value from the script's persistent storage.",GM_deleteValues:"Delete multiple values from the script's persistent storage.",GM_listValues:"List all keys in the script's persistent storage.",GM_addValueChangeListener:"Listen for changes to script storage values.",GM_removeValueChangeListener:"Remove a script storage value change listener.",GM_xmlhttpRequest:"Make cross-origin network requests; target hosts usually need to be allowed with @connect.",GM_download:"Download files. Accepts a URL and filename, or a details object with fields such as url, name, headers, and saveAs, and returns an abortable handle.",GM_openInTab:"Open a new tab, with options such as foreground or background opening.",GM_closeInTab:"Close a tab opened or managed by the script.",GM_getTab:"Read temporary data associated with the current tab.",GM_saveTab:"Save temporary data associated with the current tab.",GM_getTabs:"Read all temporary tab data saved by the script.",GM_notification:"Show a browser notification and handle events such as click or close.",GM_closeNotification:"Close a specific script notification.",GM_updateNotification:"Update a specific script notification.",GM_setClipboard:"Write to the system clipboard.",GM_registerMenuCommand:"Register a script menu command.",GM_unregisterMenuCommand:"Unregister a script menu command.",CAT_registerMenuInput:"ScriptCat API: register a script menu command with an input field.",CAT_unregisterMenuInput:"ScriptCat API: unregister a script menu command with an input field.",GM_addStyle:"Inject CSS into the page.",GM_addElement:"Create and insert an element into the page.",GM_getResourceText:"Read the text content of a resource declared with @resource.",GM_getResourceURL:"Get the URL of a resource declared with @resource.",GM_cookie:"Access the Cookie API to read, write, or delete cookies.",CAT_fetchBlob:"ScriptCat internal API: read an extension-side accessible resource and return a Blob.",CAT_fileStorage:"ScriptCat API: access script file storage.",CAT_userConfig:"ScriptCat API: access script user configuration.",CAT_scriptLoaded:"ScriptCat API: wait until the script is fully loaded in @early-start scenarios.","window.close":"Allow the script to call window.close().","window.focus":"Allow the script to call window.focus().","window.onurlchange":"Allow the script to listen for URL change events."},prompt:{name:"Script name",namespace:"Script namespace",copyright:"Script copyright information",license:"Script open-source license",version:"Script version",description:"Script description",icon:"Script icon",iconURL:"Script icon",defaulticon:"Script icon",icon64:"64x64 script icon",icon64URL:"64x64 script icon",grant:"Request special script API permissions",author:"Script author","run-at":"When the script runs<br>`document-start`: inject as early as possible after URL match<br>`document-end`: inject after DOM has loaded (images etc. may still load)<br>`document-idle`: inject after all content has finished loading<br>`document-body`: inject only when a body element exists","run-in":"Environment in which the script is injected",homepage:"Script homepage",homepageURL:"Script homepage",website:"Script homepage",background:"Background script",include:"Pages whose URLs match and run this script",match:"Pages whose URLs match and run this script",exclude:"Pages whose URLs match and do NOT run this script",connect:"Sites the script can access",resource:"Imported resource files",require:"Imported external JS files","require-css":"Imported external CSS files",noframes:"Do not run the script inside `<frame>`",compatible:"Compatibility information shown on GreasyFork","inject-into":"Script injection context<br>`content`: inject into content context<br>`page`: inject into page context (default)<br>Note: SC does not support `inject-into: auto`, which chooses context based on CSP.","early-start":"Used with `run-at: document-start`. `early-start` lets the script execute even earlier than the page, but may affect performance and limit GM APIs. (SC only)",unwrap:"Makes the user script bypass sandbox wrapping and be injected and executed directly in the page’s native global scope. <br>The script can directly access and modify the page’s real global variables, but will not be able to use user script privileged APIs such as GM.*. <br>Commonly used in scenarios that require deep interaction with native page scripts or when migrating from regular page scripts.",definition:"ScriptCat-only: URL of a `.d.ts` file used for editor auto-completion",antifeature:`Related to script markets: unwanted features should include this description value
referral-link: This script modifies or redirects to the author's referral link
ads: This script inserts ads on the pages you visit
payment: This script requires payment to be used properly
miner: This script engages in mining activities
membership: This script requires registration as a member to be used properly
tracking: This script tracks your user information`.replace(/\n/g,"<br>"),updateURL:"URL used to check for script updates",downloadURL:"URL used to download script updates",supportURL:"Support site / bug report page",source:"Script source code page",scriptUrl:"User script URL referenced by a subscription script",storageName:"Script value storage name, used to share one storage area across multiple scripts",tag:"Script tags, separated by commas or spaces",cloudCat:"Marks the script as exportable to a CloudCat cloud script package",cloudServer:"CloudCat cloud service used by the script",exportValue:"Script storage values to export when exporting as a cloud script",exportCookie:"Cookies to export when exporting as a cloud script",crontab:`Scheduled script crontab examples (not for cloud scripts)
* * * * * * Run every second
* * * * * Run every minute
0 */6 * * * Run once at minute 0 every 6 hours
15 */6 * * * Run once at minute 15 every 6 hours
* once * * * Run once every hour
* * once * * Run once every day
* 10 once * * Run once between 10:00-10:59 each day; if it runs at 10:04, it won't run again that day between 10:05-10:59
* 1,3,5 once * * Run once at 1:00, 3:00, 5:00 each day; if it runs at 1:00, it won't run again at 3:00 or 5:00
* */4 once * * Check and run once every 4 hours; if it runs at 4:00, it won't run again that day at 8:00, 12:00, 16:00, 20:00, 24:00
* 10-23 once * * Run once between 10:00-23:59 each day; if it runs at 10:04, it won't run again that day between 10:05-23:59
* once 13 * * Run once every hour on the 13th day of each month
* once(9-17) * * * Run once per hour during hours 9 to 17 each day
0,30 once * * * Run once per hour; whichever of minute 0 or 30 comes first, the other is skipped
* * once(9-18) * * Run once per day during the 9th to 18th of each month
* * * * once(1-5) Run once per week; only on weekdays Monday to Friday`.replace(/\n/g,"<br>")}},"zh-TW":{title:"繁體中文",thisIsAUserScript:"一個使用者腳本",undefinedPrompt:"未定義的提示符",quickfix:"修復 {0} 問題",addEslintDisableNextLine:"新增 eslint-disable-next-line 註解",addEslintDisable:"新增 eslint-disable 註解",declareGlobal:"將 '{0}' 宣告為全域變數 (/* global */)",removeConnectWildcard:"移除 @connect 萬用字元，改為 {0}",replaceMatchTldWildcardWithInclude:"將 @match 頂級網域萬用字元改為 @include {0}",replaceIncludeWithMatch:"將 @include 改為 @match {0}",grantConflict:"@grant none 不能和 GM API 同時使用；請移除 none 或所有 GM API。",grantValuePrompts:{none:"不申請特殊 GM API 權限，腳本會以接近一般頁面腳本的方式執行。",unsafeWindow:"存取頁面自身的 window 物件，用於和網頁原生腳本互動。",GM_getValue:"讀取腳本持久化儲存中的單一值。",GM_getValues:"批次讀取腳本持久化儲存中的多個值。",GM_setValue:"寫入腳本持久化儲存中的單一值。",GM_setValues:"批次寫入腳本持久化儲存中的多個值。",GM_deleteValue:"刪除腳本持久化儲存中的單一值。",GM_deleteValues:"批次刪除腳本持久化儲存中的多個值。",GM_listValues:"列出腳本持久化儲存中的所有鍵名。",GM_addValueChangeListener:"監聽腳本儲存值的變化。",GM_removeValueChangeListener:"移除腳本儲存值變化監聽器。",GM_xmlhttpRequest:"發起跨來源網路請求；目標主機通常需要配合 @connect 宣告允許的網域。",GM_download:"下載檔案。支援傳入 URL 與檔名，或傳入包含 url、name、headers、saveAs 等欄位的詳細物件，並回傳可 abort 的控制代碼。",GM_openInTab:"開啟新分頁，並可控制前景或背景開啟等選項。",GM_closeInTab:"關閉由腳本開啟或管理的分頁。",GM_getTab:"讀取目前分頁關聯的暫存資料。",GM_saveTab:"儲存目前分頁關聯的暫存資料。",GM_getTabs:"讀取腳本儲存的所有分頁暫存資料。",GM_notification:"顯示瀏覽器通知，並可處理點擊、關閉等回呼。",GM_closeNotification:"關閉指定的腳本通知。",GM_updateNotification:"更新指定的腳本通知內容。",GM_setClipboard:"寫入系統剪貼簿。",GM_registerMenuCommand:"註冊腳本選單命令。",GM_unregisterMenuCommand:"取消註冊腳本選單命令。",CAT_registerMenuInput:"ScriptCat 擴充 API：註冊帶輸入框的腳本選單命令。",CAT_unregisterMenuInput:"ScriptCat 擴充 API：取消註冊帶輸入框的腳本選單命令。",GM_addStyle:"向頁面注入 CSS 樣式。",GM_addElement:"向頁面建立並插入元素。",GM_getResourceText:"讀取 @resource 宣告資源的文字內容。",GM_getResourceURL:"取得 @resource 宣告資源的 URL。",GM_cookie:"存取 Cookie API，用於讀取、寫入或刪除 Cookie。",CAT_fetchBlob:"ScriptCat 內部擴充 API：讀取擴充側可存取資源並回傳 Blob。",CAT_fileStorage:"ScriptCat 擴充 API：存取腳本檔案儲存能力。",CAT_userConfig:"ScriptCat 擴充 API：存取腳本使用者設定。",CAT_scriptLoaded:"ScriptCat 擴充 API：在 @early-start 場景下等待腳本完整載入完成。","window.close":"允許腳本呼叫 window.close()。","window.focus":"允許腳本呼叫 window.focus()。","window.onurlchange":"允許腳本監聽 URL 變化事件。"},prompt:{name:"腳本名稱",namespace:"腳本命名空間",copyright:"腳本的版權資訊",license:"腳本的開源協議",version:"腳本版本",description:"腳本描述",icon:"腳本圖示",iconURL:"腳本圖示",defaulticon:"腳本圖示",icon64:"64x64 大小的腳本圖示",icon64URL:"64x64 大小的腳本圖示",grant:"腳本特殊 Api 權限申請",author:"腳本作者","run-at":"腳本的執行時間<br>`document-start`：在前端匹配到網址後，以最快速度將腳本注入頁面<br>`document-end`：DOM 載入完成後注入腳本，此時頁面腳本與圖像資源可能仍在載入<br>`document-idle`：所有內容載入完成後注入腳本<br>`document-body`：僅在頁面存在 body 元素時才注入腳本","run-in":"腳本注入的環境",homepage:"腳本首頁",homepageURL:"腳本首頁",website:"腳本首頁",background:"背景腳本",include:"腳本匹配 url 執行的頁面",match:"腳本匹配 url 執行的頁面",exclude:"腳本匹配 url 不執行的頁面",connect:"取得網站的存取權限",resource:"引入資源檔案",require:"引入外部 js 檔","require-css":"引入外部 css 檔",noframes:"表示腳本不在 `<frame>` 中執行",compatible:"用於在 GreasyFork 中顯示腳本相容性資訊","inject-into":"腳本注入環境<br>`content`：將腳本注入 content 環境<br>`page`：將腳本注入網頁環境（預設）<br>註：SC 不支援依據 CSP 判斷是否注入 content 環境的 `inject-into: auto`。","early-start":"配合 `run-at: document-start` 使用，`early-start` 可以比網頁更早載入並執行腳本，但可能造成效能問題與 GM API 限制。（SC 獨有）",unwrap:"讓使用者腳本不經過沙箱封裝，直接注入並執行於頁面的原生全域作用域中。<br>腳本可直接存取並修改頁面真實的全域變數，但將無法使用 GM.* 等使用者腳本的特權 API。<br>常用於需要與頁面原生腳本深度互動，或從一般頁面腳本遷移的場景。",definition:"ScriptCat 特有功能：一個 `.d.ts` 檔案的引用網址，可啟用編輯器自動提示",antifeature:`與腳本市場相關，不受歡迎的功能需要加上此描述值
referral-link：此腳本會修改或重新導向至作者的返傭連結
ads：此腳本會在您存取的頁面上插入廣告
payment：此腳本需要您付費才能正常使用
miner：此腳本存在挖礦行為
membership：此腳本需要註冊會員才能正常使用
tracking：此腳本會追蹤您的使用者資訊`.replace(/\n/g,"<br>"),updateURL:"腳本檢查更新的 url",downloadURL:"腳本更新的下載網址",supportURL:"支援站點、錯誤回報頁面",source:"腳本原始碼頁面",scriptUrl:"訂閱腳本中引用的使用者腳本網址",storageName:"腳本值儲存空間名稱，用於讓多個腳本共享同一個儲存空間",tag:"腳本標籤，多個標籤可用逗號或空格分隔",cloudCat:"標記腳本支援匯出為 CloudCat 雲端腳本套件",cloudServer:"腳本使用的 CloudCat 雲端服務",exportValue:"匯出為雲端腳本時需要匯出的腳本儲存值",exportCookie:"匯出為雲端腳本時需要匯出的 Cookie",crontab:`排程腳本 crontab 參考（不適用於雲端腳本）
* * * * * * 每秒執行一次
* * * * * 每分鐘執行一次
0 */6 * * * 每 6 小時的第 0 分執行一次
15 */6 * * * 每 6 小時的第 15 分執行一次
* once * * * 每小時執行一次
* * once * * 每天執行一次
* 10 once * * 每天 10:00-10:59 執行一次，若在 10:04 已執行，當日 10:05-10:59 不再執行
* 1,3,5 once * * 每天 1/3/5 點執行一次，若 1 點已執行，當天 3、5 點不再執行
* */4 once * * 每隔 4 小時檢查並執行一次，若 4 點已執行，當天 8/12/16/20/24 點不再執行
* 10-23 once * * 每天 10:00-23:59 執行一次，若 10:04 已執行，當日 10:05-23:59 不再執行
* once 13 * * 每月 13 號的每小時執行一次
* once(9-17) * * * 每天 9 時至 17 時期間，每小時執行一次
0,30 once * * * 每小時在 0 分或 30 分中最早命中的那次執行，本小時不再重複
* * once(9-18) * * 每月 9 號至 18 號期間，每天執行一次
* * * * once(1-5) 每週一至週五期間，每週執行一次`.replace(/\n/g,"<br>")}},"ja-JP":{title:"日本語",thisIsAUserScript:"ユーザースクリプト",undefinedPrompt:"未定義のプロンプト",quickfix:"{0} の問題を修正",addEslintDisableNextLine:"eslint-disable-next-line コメントを追加",addEslintDisable:"eslint-disable コメントを追加",declareGlobal:"'{0}' をグローバル変数として宣言 (/* global */)",removeConnectWildcard:"@connect のワイルドカードを削除: {0}",replaceMatchTldWildcardWithInclude:"@match の TLD ワイルドカードを @include {0} に置換",replaceIncludeWithMatch:"@include を @match {0} に置換",grantConflict:"@grant none は GM API と同時に使えません。none またはすべての GM API を削除してください。",grantValuePrompts:{none:"特別な GM API 権限を要求せず、通常のページスクリプトに近い形で実行します。",unsafeWindow:"ページ自身の window オブジェクトにアクセスし、ページのネイティブスクリプトと連携します。",GM_getValue:"スクリプトの永続ストレージから 1 つの値を読み取ります。",GM_getValues:"スクリプトの永続ストレージから複数の値をまとめて読み取ります。",GM_setValue:"スクリプトの永続ストレージに 1 つの値を書き込みます。",GM_setValues:"スクリプトの永続ストレージに複数の値をまとめて書き込みます。",GM_deleteValue:"スクリプトの永続ストレージから 1 つの値を削除します。",GM_deleteValues:"スクリプトの永続ストレージから複数の値をまとめて削除します。",GM_listValues:"スクリプトの永続ストレージ内のすべてのキーを列挙します。",GM_addValueChangeListener:"スクリプトのストレージ値の変更を監視します。",GM_removeValueChangeListener:"ストレージ値変更リスナーを削除します。",GM_xmlhttpRequest:"クロスオリジンのネットワークリクエストを行います。対象ホストは通常 @connect で許可する必要があります。",GM_download:"ファイルをダウンロードします。URL とファイル名、または url、name、headers、saveAs などを含む詳細オブジェクトを受け取り、abort 可能なハンドルを返します。",GM_openInTab:"新しいタブを開き、前面または背面で開くなどのオプションを指定できます。",GM_closeInTab:"スクリプトが開いた、または管理しているタブを閉じます。",GM_getTab:"現在のタブに関連付けられた一時データを読み取ります。",GM_saveTab:"現在のタブに関連付けられた一時データを保存します。",GM_getTabs:"スクリプトが保存したすべてのタブ一時データを読み取ります。",GM_notification:"ブラウザー通知を表示し、クリックや閉じる操作などを処理できます。",GM_closeNotification:"指定したスクリプト通知を閉じます。",GM_updateNotification:"指定したスクリプト通知を更新します。",GM_setClipboard:"システムクリップボードへ書き込みます。",GM_registerMenuCommand:"スクリプトメニューコマンドを登録します。",GM_unregisterMenuCommand:"スクリプトメニューコマンドの登録を解除します。",CAT_registerMenuInput:"ScriptCat API: 入力欄付きのスクリプトメニューコマンドを登録します。",CAT_unregisterMenuInput:"ScriptCat API: 入力欄付きのスクリプトメニューコマンドの登録を解除します。",GM_addStyle:"ページに CSS スタイルを注入します。",GM_addElement:"ページに要素を作成して挿入します。",GM_getResourceText:"@resource で宣言されたリソースのテキスト内容を読み取ります。",GM_getResourceURL:"@resource で宣言されたリソースの URL を取得します。",GM_cookie:"Cookie API にアクセスし、Cookie の読み取り、書き込み、削除を行います。",CAT_fetchBlob:"ScriptCat 内部 API: 拡張機能側でアクセス可能なリソースを読み取り Blob を返します。",CAT_fileStorage:"ScriptCat API: スクリプトのファイルストレージへアクセスします。",CAT_userConfig:"ScriptCat API: スクリプトのユーザー設定へアクセスします。",CAT_scriptLoaded:"ScriptCat API: @early-start の場面でスクリプトが完全に読み込まれるまで待機します。","window.close":"スクリプトによる window.close() の呼び出しを許可します。","window.focus":"スクリプトによる window.focus() の呼び出しを許可します。","window.onurlchange":"スクリプトによる URL 変更イベントの監視を許可します。"},prompt:{name:"スクリプト名",namespace:"スクリプトの名前空間",copyright:"スクリプトの著作権情報",license:"スクリプトのライセンス",version:"スクリプトのバージョン",description:"スクリプトの説明",icon:"スクリプトのアイコン",iconURL:"スクリプトのアイコン",defaulticon:"スクリプトのアイコン",icon64:"64x64 サイズのスクリプトアイコン",icon64URL:"64x64 サイズのスクリプトアイコン",grant:"スクリプトが要求する特別な API 権限",author:"スクリプトの作者","run-at":"スクリプトの実行タイミング<br>`document-start`：URL がマッチした直後、できるだけ早くスクリプトを注入<br>`document-end`：DOM 読み込み完了後に注入（画像などは読み込み中の可能性あり）<br>`document-idle`：ページ内のすべての読み込み完了後に注入<br>`document-body`：body 要素が存在する場合のみ注入","run-in":"スクリプトを注入するコンテキスト",homepage:"スクリプトのホームページ",homepageURL:"スクリプトのホームページ",website:"スクリプトのホームページ",background:"バックグラウンドスクリプト",include:"スクリプトを実行する URL パターン",match:"スクリプトを実行する URL パターン",exclude:"スクリプトを実行しない URL パターン",connect:"アクセス権を要求するサイト",resource:"読み込むリソースファイル",require:"読み込む外部 JS ファイル","require-css":"読み込む外部 CSS ファイル",noframes:"スクリプトを `<frame>` 内では実行しない",compatible:"GreasyFork に表示される互換性情報","inject-into":"スクリプトの注入コンテキスト<br>`content`：コンテンツスクリプト環境に注入<br>`page`：ページコンテキストに注入（既定）<br>注：SC は CSP に基づき自動でコンテキストを切り替える `inject-into: auto` には対応していません。","early-start":"`run-at: document-start` と併用します。`early-start` を指定するとページよりも早くスクリプトを実行できますが、パフォーマンスへの影響や GM API の制限が発生する場合があります（SC 独自機能）。",unwrap:"ユーザースクリプトをサンドボックスでラップせず、ページのネイティブなグローバルスコープに直接注入して実行します。<br>スクリプトはページの実際のグローバル変数に直接アクセスおよび変更できますが、GM.* などのユーザースクリプトの特権 API は使用できなくなります。<br>ページのネイティブスクリプトとの深い連携が必要な場合や、通常のページスクリプトから移行する際によく使用されます。",definition:"ScriptCat 専用機能：`.d.ts` ファイルの URL。エディタの補完を有効にします。",antifeature:`スクリプトマーケットに関連します。好まれない機能にはこの説明値を追加する必要があります
referral-link：このスクリプトは作者のアフィリエイトリンクに変更またはリダイレクトします
ads：このスクリプトはアクセスしたページに広告を挿入します
payment：このスクリプトは正常に使用するために支払いが必要です
miner：このスクリプトにはマイニング動作があります
membership：このスクリプトは正常に使用するためにメンバー登録が必要です
tracking：このスクリプトはユーザー情報を追跡します`.replace(/\n/g,"<br>"),updateURL:"スクリプト更新を確認する URL",downloadURL:"スクリプト更新をダウンロードする URL",supportURL:"サポートサイト・バグ報告ページ",source:"スクリプトのソースコードページ",scriptUrl:"サブスクリプションスクリプトで参照するユーザースクリプト URL",storageName:"複数のスクリプトで同じ保存領域を共有するためのスクリプト値ストレージ名",tag:"スクリプトタグ。複数のタグはカンマまたはスペースで区切ります",cloudCat:"スクリプトを CloudCat クラウドスクリプトパッケージとしてエクスポート可能にする印",cloudServer:"スクリプトが使用する CloudCat クラウドサービス",exportValue:"クラウドスクリプトとしてエクスポートする際に出力するスクリプト保存値",exportCookie:"クラウドスクリプトとしてエクスポートする際に出力する Cookie",crontab:`スケジュールスクリプトの crontab 例（クラウドスクリプトには非対応）
* * * * * * 毎秒実行
* * * * * 毎分実行
0 */6 * * * 6 時間ごとに 0 分に 1 回実行
15 */6 * * * 6 時間ごとに 15 分に 1 回実行
* once * * * 毎時 1 回実行
* * once * * 毎日 1 回実行
* 10 once * * 毎日 10:00-10:59 の間に 1 回実行。10:04 に実行された場合、その日は 10:05-10:59 に再実行されません
* 1,3,5 once * * 毎日 1/3/5 時に 1 回実行。1 時に実行された場合、その日は 3 時と 5 時に再実行されません
* */4 once * * 4 時間ごとに確認して 1 回実行。4 時に実行された場合、その日は 8/12/16/20/24 時に再実行されません
* 10-23 once * * 毎日 10:00-23:59 の間に 1 回実行。10:04 に実行された場合、その日は 10:05-23:59 に再実行されません
* once 13 * * 毎月 13 日の各時間帯で 1 回実行
* once(9-17) * * * 毎日 9 時〜17 時の間、毎時 1 回実行
0,30 once * * * 毎時 0 分または 30 分のうち最初に命中した方のみ実行、同じ時間内に再実行なし
* * once(9-18) * * 毎月 9 日〜18 日の期間中、毎日 1 回実行
* * * * once(1-5) 毎週月曜〜金曜の期間中、毎週 1 回実行`.replace(/\n/g,"<br>")}},"de-DE":{title:"Deutsch",thisIsAUserScript:"Ein Benutzerskript",undefinedPrompt:"Undefinierter Prompt",quickfix:"{0}-Problem beheben",addEslintDisableNextLine:"eslint-disable-next-line Kommentar hinzuf\xfcgen",addEslintDisable:"eslint-disable Kommentar hinzuf\xfcgen",declareGlobal:"'{0}' als globale Variable deklarieren (/* global */)",removeConnectWildcard:"@connect-Wildcard entfernen: {0}",replaceMatchTldWildcardWithInclude:"@match-TLD-Wildcard durch @include {0} ersetzen",replaceIncludeWithMatch:"@include durch @match {0} ersetzen",grantConflict:"@grant none kann nicht zusammen mit GM-APIs verwendet werden. Entfernen Sie none oder alle GM-APIs.",grantValuePrompts:{none:"Fordert keine speziellen GM-API-Berechtigungen an; das Skript l\xe4uft eher wie ein normales Seitenskript.",unsafeWindow:"Greift auf das window-Objekt der Seite zu, um mit nativen Seitenskripten zu interagieren.",GM_getValue:"Liest einen Wert aus dem persistenten Skriptspeicher.",GM_getValues:"Liest mehrere Werte aus dem persistenten Skriptspeicher.",GM_setValue:"Schreibt einen Wert in den persistenten Skriptspeicher.",GM_setValues:"Schreibt mehrere Werte in den persistenten Skriptspeicher.",GM_deleteValue:"L\xf6scht einen Wert aus dem persistenten Skriptspeicher.",GM_deleteValues:"L\xf6scht mehrere Werte aus dem persistenten Skriptspeicher.",GM_listValues:"Listet alle Schl\xfcssel im persistenten Skriptspeicher auf.",GM_addValueChangeListener:"\xdcberwacht \xc4nderungen an Skriptspeicherwerten.",GM_removeValueChangeListener:"Entfernt einen Listener f\xfcr \xc4nderungen an Skriptspeicherwerten.",GM_xmlhttpRequest:"F\xfchrt Cross-Origin-Netzwerkanfragen aus; Zielhosts m\xfcssen normalerweise mit @connect erlaubt werden.",GM_download:"L\xe4dt Dateien herunter. Akzeptiert URL und Dateiname oder ein Detailobjekt mit Feldern wie url, name, headers und saveAs und gibt ein abbrechbares Handle zur\xfcck.",GM_openInTab:"\xd6ffnet einen neuen Tab mit Optionen wie \xd6ffnen im Vorder- oder Hintergrund.",GM_closeInTab:"Schlie\xdft einen vom Skript ge\xf6ffneten oder verwalteten Tab.",GM_getTab:"Liest tempor\xe4re Daten, die dem aktuellen Tab zugeordnet sind.",GM_saveTab:"Speichert tempor\xe4re Daten, die dem aktuellen Tab zugeordnet sind.",GM_getTabs:"Liest alle vom Skript gespeicherten tempor\xe4ren Tabdaten.",GM_notification:"Zeigt eine Browserbenachrichtigung an und verarbeitet Ereignisse wie Klick oder Schlie\xdfen.",GM_closeNotification:"Schlie\xdft eine bestimmte Skriptbenachrichtigung.",GM_updateNotification:"Aktualisiert eine bestimmte Skriptbenachrichtigung.",GM_setClipboard:"Schreibt in die Systemzwischenablage.",GM_registerMenuCommand:"Registriert einen Skript-Men\xfcbefehl.",GM_unregisterMenuCommand:"Hebt die Registrierung eines Skript-Men\xfcbefehls auf.",CAT_registerMenuInput:"ScriptCat-API: Registriert einen Skript-Men\xfcbefehl mit Eingabefeld.",CAT_unregisterMenuInput:"ScriptCat-API: Hebt die Registrierung eines Skript-Men\xfcbefehls mit Eingabefeld auf.",GM_addStyle:"Injiziert CSS-Stile in die Seite.",GM_addElement:"Erstellt ein Element und f\xfcgt es in die Seite ein.",GM_getResourceText:"Liest den Textinhalt einer mit @resource deklarierten Ressource.",GM_getResourceURL:"Ruft die URL einer mit @resource deklarierten Ressource ab.",GM_cookie:"Greift auf die Cookie-API zu, um Cookies zu lesen, zu schreiben oder zu l\xf6schen.",CAT_fetchBlob:"Interne ScriptCat-API: Liest eine erweiterungsseitig verf\xfcgbare Ressource und gibt einen Blob zur\xfcck.",CAT_fileStorage:"ScriptCat-API: Zugriff auf den Dateispeicher des Skripts.",CAT_userConfig:"ScriptCat-API: Zugriff auf die Benutzerkonfiguration des Skripts.",CAT_scriptLoaded:"ScriptCat-API: Wartet in @early-start-Szenarien, bis das Skript vollst\xe4ndig geladen ist.","window.close":"Erlaubt dem Skript, window.close() aufzurufen.","window.focus":"Erlaubt dem Skript, window.focus() aufzurufen.","window.onurlchange":"Erlaubt dem Skript, URL-\xc4nderungsereignisse zu \xfcberwachen."},prompt:{name:"Skriptname",namespace:"Skript-Namensraum",copyright:"Urheberrechtsinformationen des Skripts",license:"Open-Source-Lizenz des Skripts",version:"Skriptversion",description:"Skriptbeschreibung",icon:"Skript-Symbol",iconURL:"Skript-Symbol",defaulticon:"Skript-Symbol",icon64:"64x64 Skript-Symbol",icon64URL:"64x64 Skript-Symbol",grant:"Angeforderte spezielle API-Berechtigungen",author:"Skriptautor","run-at":"Zeitpunkt der Skriptausf\xfchrung<br>`document-start`: so fr\xfch wie m\xf6glich nach URL-Match injizieren<br>`document-end`: nach dem Laden des DOM injizieren (Bilder usw. k\xf6nnen noch laden)<br>`document-idle`: nach vollst\xe4ndigem Laden aller Inhalte injizieren<br>`document-body`: nur injizieren, wenn ein body-Element vorhanden ist","run-in":"Kontext, in den das Skript injiziert wird",homepage:"Skript-Homepage",homepageURL:"Skript-Homepage",website:"Skript-Homepage",background:"Hintergrundskript",include:"Seiten-URLs, auf denen das Skript ausgef\xfchrt wird",match:"Seiten-URLs, auf denen das Skript ausgef\xfchrt wird",exclude:"Seiten-URLs, auf denen das Skript nicht ausgef\xfchrt wird",connect:"Websites, auf die das Skript zugreifen darf",resource:"Zu ladende Ressourcendateien",require:"Zu ladende externe JS-Dateien","require-css":"Zu ladende externe CSS-Dateien",noframes:"Skript nicht innerhalb von `<frame>` ausf\xfchren",compatible:"Kompatibilit\xe4tsinformationen f\xfcr GreasyFork","inject-into":"Skript-Injektionskontext<br>`content`: in den Content-Kontext injizieren<br>`page`: in den Seitenkontext injizieren (Standard)<br>Hinweis: SC unterst\xfctzt `inject-into: auto` nicht, bei dem der Kontext \xfcber CSP gew\xe4hlt wird.","early-start":"Wird mit `run-at: document-start` verwendet. `early-start` l\xe4sst das Skript noch vor der Seite laufen, kann aber die Leistung beeintr\xe4chtigen und GM-APIs einschr\xe4nken. (Nur in SC)",unwrap:"Erm\xf6glicht es, das Benutzerskript ohne Sandbox-Kapselung direkt in den nativen globalen G\xfcltigkeitsbereich der Seite zu injizieren und auszuf\xfchren. <br>Das Skript kann direkt auf die tats\xe4chlichen globalen Variablen der Seite zugreifen und diese ver\xe4ndern, kann jedoch keine privilegierten Benutzerskript-APIs wie GM.* verwenden. <br>Wird h\xe4ufig in Szenarien eingesetzt, die eine tiefe Interaktion mit nativen Seitenskripten erfordern oder bei der Migration von normalen Seitenskripten.",definition:"Nur f\xfcr ScriptCat: URL zu einer `.d.ts`-Datei f\xfcr Editor-Autovervollst\xe4ndigung",antifeature:`Bezieht sich auf Script-Marktpl\xe4tze: unerw\xfcnschte Funktionen sollten diesen Beschreibungswert enthalten
referral-link: Dieses Skript modifiziert oder leitet zu den Affiliate-Links des Autors um
ads: Dieses Skript f\xfcgt Werbung auf den von Ihnen besuchten Seiten ein
payment: Dieses Skript erfordert eine Zahlung f\xfcr die normale Nutzung
miner: Dieses Skript hat Mining-Verhalten
membership: Dieses Skript erfordert eine Mitgliedschaftsregistrierung f\xfcr die normale Nutzung
tracking: Dieses Skript verfolgt Ihre Benutzerinformationen`.replace(/\n/g,"<br>"),updateURL:"URL zur Aktualisierungspr\xfcfung des Skripts",downloadURL:"URL zum Herunterladen von Skriptaktualisierungen",supportURL:"Support-Seite / Bugtracker",source:"Quellcode-Seite des Skripts",scriptUrl:"Benutzerskript-URL, die von einem Abonnement-Skript referenziert wird",storageName:"Speichername f\xfcr Skriptwerte, um einen Speicherbereich mit mehreren Skripten zu teilen",tag:"Skript-Tags, getrennt durch Kommas oder Leerzeichen",cloudCat:"Markiert das Skript als exportierbar in ein CloudCat-Cloud-Skriptpaket",cloudServer:"Vom Skript verwendeter CloudCat-Clouddienst",exportValue:"Skript-Speicherwerte, die beim Export als Cloud-Skript exportiert werden",exportCookie:"Cookies, die beim Export als Cloud-Skript exportiert werden",crontab:`Beispiele f\xfcr geplante Skripte (crontab, nicht f\xfcr Cloud-Skripte)
* * * * * * Jede Sekunde ausf\xfchren
* * * * * Jede Minute ausf\xfchren
0 */6 * * * Alle 6 Stunden zur Minute 0 ausf\xfchren
15 */6 * * * Alle 6 Stunden zur Minute 15 ausf\xfchren
* once * * * Einmal pro Stunde ausf\xfchren
* * once * * Einmal pro Tag ausf\xfchren
* 10 once * * Einmal t\xe4glich zwischen 10:00-10:59; wenn um 10:04 ausgef\xfchrt, an diesem Tag nicht erneut zwischen 10:05-10:59
* 1,3,5 once * * Einmal t\xe4glich um 1:00, 3:00, 5:00; wenn um 1:00 ausgef\xfchrt, an diesem Tag nicht erneut um 3:00 oder 5:00
* */4 once * * Alle 4 Stunden pr\xfcfen und einmal ausf\xfchren; wenn um 4:00 ausgef\xfchrt, an diesem Tag nicht erneut um 8:00, 12:00, 16:00, 20:00, 24:00
* 10-23 once * * Einmal t\xe4glich zwischen 10:00-23:59; wenn um 10:04 ausgef\xfchrt, an diesem Tag nicht erneut zwischen 10:05-23:59
* once 13 * * Einmal st\xfcndlich am 13. Tag jedes Monats ausf\xfchren
* once(9-17) * * * Einmal pro Stunde zwischen 9 und 17 Uhr jeden Tag
0,30 once * * * Einmal pro Stunde; Minute 0 oder 30 — der erste Treffer gewinnt, der andere wird \xfcbersprungen
* * once(9-18) * * Einmal pro Tag vom 9. bis 18. des Monats
* * * * once(1-5) Einmal pro Woche, nur von Montag bis Freitag`.replace(/\n/g,"<br>")}},"vi-VN":{title:"Tiếng Việt",thisIsAUserScript:"Một user script",undefinedPrompt:"Prompt chưa được định nghĩa",quickfix:"Sửa lỗi {0}",addEslintDisableNextLine:"Th\xeam ch\xfa th\xedch eslint-disable-next-line",addEslintDisable:"Th\xeam ch\xfa th\xedch eslint-disable",declareGlobal:"Khai b\xe1o '{0}' l\xe0 biến to\xe0n cục (/* global */)",removeConnectWildcard:"Bỏ k\xfd tự đại diện @connect: {0}",replaceMatchTldWildcardWithInclude:"Thay wildcard TLD @match bằng @include {0}",replaceIncludeWithMatch:"Thay @include bằng @match {0}",grantConflict:"@grant none kh\xf4ng thể d\xf9ng c\xf9ng GM API. H\xe3y x\xf3a none hoặc tất cả GM API.",grantValuePrompts:{none:"Kh\xf4ng y\xeau cầu quyền GM API đặc biệt; script chạy gần giống script trang th\xf4ng thường.",unsafeWindow:"Truy cập đối tượng window thật của trang để tương t\xe1c với script gốc của trang.",GM_getValue:"Đọc một gi\xe1 trị từ bộ nhớ lưu trữ bền vững của script.",GM_getValues:"Đọc nhiều gi\xe1 trị từ bộ nhớ lưu trữ bền vững của script.",GM_setValue:"Ghi một gi\xe1 trị v\xe0o bộ nhớ lưu trữ bền vững của script.",GM_setValues:"Ghi nhiều gi\xe1 trị v\xe0o bộ nhớ lưu trữ bền vững của script.",GM_deleteValue:"X\xf3a một gi\xe1 trị khỏi bộ nhớ lưu trữ bền vững của script.",GM_deleteValues:"X\xf3a nhiều gi\xe1 trị khỏi bộ nhớ lưu trữ bền vững của script.",GM_listValues:"Liệt k\xea tất cả kh\xf3a trong bộ nhớ lưu trữ bền vững của script.",GM_addValueChangeListener:"Theo d\xf5i thay đổi của gi\xe1 trị trong bộ nhớ script.",GM_removeValueChangeListener:"Gỡ bộ lắng nghe thay đổi gi\xe1 trị trong bộ nhớ script.",GM_xmlhttpRequest:"Gửi y\xeau cầu mạng cross-origin; host đ\xedch thường cần được cho ph\xe9p bằng @connect.",GM_download:"Tải tệp xuống. Nhận URL v\xe0 t\xean tệp, hoặc đối tượng chi tiết c\xf3 c\xe1c trường như url, name, headers, saveAs, v\xe0 trả về handle c\xf3 thể abort.",GM_openInTab:"Mở tab mới, c\xf3 thể chọn mở ở nền hoặc ph\xeda trước.",GM_closeInTab:"Đ\xf3ng tab do script mở hoặc quản l\xfd.",GM_getTab:"Đọc dữ liệu tạm thời gắn với tab hiện tại.",GM_saveTab:"Lưu dữ liệu tạm thời gắn với tab hiện tại.",GM_getTabs:"Đọc tất cả dữ liệu tab tạm thời m\xe0 script đ\xe3 lưu.",GM_notification:"Hiển thị th\xf4ng b\xe1o tr\xecnh duyệt v\xe0 xử l\xfd c\xe1c sự kiện như nhấp hoặc đ\xf3ng.",GM_closeNotification:"Đ\xf3ng một th\xf4ng b\xe1o script cụ thể.",GM_updateNotification:"Cập nhật một th\xf4ng b\xe1o script cụ thể.",GM_setClipboard:"Ghi v\xe0o clipboard hệ thống.",GM_registerMenuCommand:"Đăng k\xfd lệnh menu của script.",GM_unregisterMenuCommand:"Hủy đăng k\xfd lệnh menu của script.",CAT_registerMenuInput:"API ScriptCat: đăng k\xfd lệnh menu script c\xf3 \xf4 nhập.",CAT_unregisterMenuInput:"API ScriptCat: hủy đăng k\xfd lệnh menu script c\xf3 \xf4 nhập.",GM_addStyle:"Ch\xe8n CSS v\xe0o trang.",GM_addElement:"Tạo v\xe0 ch\xe8n phần tử v\xe0o trang.",GM_getResourceText:"Đọc nội dung văn bản của t\xe0i nguy\xean khai b\xe1o bằng @resource.",GM_getResourceURL:"Lấy URL của t\xe0i nguy\xean khai b\xe1o bằng @resource.",GM_cookie:"Truy cập Cookie API để đọc, ghi hoặc x\xf3a cookie.",CAT_fetchBlob:"API nội bộ ScriptCat: đọc t\xe0i nguy\xean c\xf3 thể truy cập từ ph\xeda tiện \xedch v\xe0 trả về Blob.",CAT_fileStorage:"API ScriptCat: truy cập bộ nhớ tệp của script.",CAT_userConfig:"API ScriptCat: truy cập cấu h\xecnh người d\xf9ng của script.",CAT_scriptLoaded:"API ScriptCat: chờ script tải ho\xe0n tất trong t\xecnh huống @early-start.","window.close":"Cho ph\xe9p script gọi window.close().","window.focus":"Cho ph\xe9p script gọi window.focus().","window.onurlchange":"Cho ph\xe9p script lắng nghe sự kiện thay đổi URL."},prompt:{name:"T\xean script",namespace:"Namespace của script",copyright:"Th\xf4ng tin bản quyền của script",license:"Giấy ph\xe9p m\xe3 nguồn mở của script",version:"Phi\xean bản script",description:"M\xf4 tả script",icon:"Biểu tượng script",iconURL:"Biểu tượng script",defaulticon:"Biểu tượng script",icon64:"Biểu tượng script k\xedch thước 64x64",icon64URL:"Biểu tượng script k\xedch thước 64x64",grant:"Quyền API đặc biệt m\xe0 script y\xeau cầu",author:"T\xe1c giả script","run-at":"Thời điểm chạy script<br>`document-start`: ch\xe8n script sớm nhất c\xf3 thể sau khi khớp URL<br>`document-end`: ch\xe8n sau khi DOM tải xong (ảnh v.v. c\xf3 thể vẫn đang tải)<br>`document-idle`: ch\xe8n sau khi to\xe0n bộ nội dung đ\xe3 tải xong<br>`document-body`: chỉ ch\xe8n khi trang c\xf3 phần tử body","run-in":"Ngữ cảnh m\xe0 script được ch\xe8n v\xe0o",homepage:"Trang chủ script",homepageURL:"Trang chủ script",website:"Trang chủ script",background:"Script nền (background)",include:"Trang c\xf3 URL khớp v\xe0 chạy script",match:"Trang c\xf3 URL khớp v\xe0 chạy script",exclude:"Trang c\xf3 URL khớp nhưng KH\xd4NG chạy script",connect:"Trang web m\xe0 script được ph\xe9p truy cập",resource:"Tệp t\xe0i nguy\xean được import",require:"Tệp JS b\xean ngo\xe0i được import","require-css":"Tệp CSS b\xean ngo\xe0i được import",noframes:"Kh\xf4ng chạy script b\xean trong `<frame>`",compatible:"Th\xf4ng tin tương th\xedch hiển thị tr\xean GreasyFork","inject-into":"Ngữ cảnh ch\xe8n script<br>`content`: ch\xe8n v\xe0o ngữ cảnh content<br>`page`: ch\xe8n v\xe0o ngữ cảnh trang (mặc định)<br>Lưu \xfd: SC kh\xf4ng hỗ trợ `inject-into: auto`, lựa chọn ngữ cảnh dựa tr\xean CSP.","early-start":"D\xf9ng c\xf9ng với `run-at: document-start`. `early-start` cho ph\xe9p script chạy sớm hơn cả trang, nhưng c\xf3 thể g\xe2y ảnh hưởng hiệu năng v\xe0 giới hạn một số GM API. (Chỉ c\xf3 trong SC)",unwrap:"Cho ph\xe9p script người d\xf9ng bỏ qua sandbox v\xe0 được ch\xe8n, thực thi trực tiếp trong phạm vi to\xe0n cục gốc của trang. <br>Script c\xf3 thể trực tiếp truy cập v\xe0 chỉnh sửa c\xe1c biến to\xe0n cục thực sự của trang, nhưng sẽ kh\xf4ng thể sử dụng c\xe1c API đặc quyền của user script như GM.*. <br>Thường được d\xf9ng trong c\xe1c trường hợp cần tương t\xe1c s\xe2u với script gốc của trang hoặc khi chuyển đổi từ script trang th\xf4ng thường.",definition:"T\xednh năng ri\xeang của ScriptCat: URL tới tệp `.d.ts` gi\xfap bật gợi \xfd tự động trong tr\xecnh soạn thảo",antifeature:`Li\xean quan đến chợ script: c\xe1c t\xednh năng kh\xf4ng được ưa th\xedch cần th\xeam gi\xe1 trị m\xf4 tả n\xe0y
referral-link: Script n\xe0y sửa đổi hoặc chuyển hướng đến li\xean kết giới thiệu của t\xe1c giả
ads: Script n\xe0y ch\xe8n quảng c\xe1o v\xe0o c\xe1c trang bạn truy cập
payment: Script n\xe0y y\xeau cầu thanh to\xe1n để sử dụng đ\xfang c\xe1ch
miner: Script n\xe0y tham gia v\xe0o c\xe1c hoạt động đ\xe0o coin
membership: Script n\xe0y y\xeau cầu đăng k\xfd l\xe0m th\xe0nh vi\xean để sử dụng đ\xfang c\xe1ch
tracking: Script n\xe0y theo d\xf5i th\xf4ng tin người d\xf9ng của bạn`.replace(/\n/g,"<br>"),updateURL:"URL d\xf9ng để kiểm tra cập nhật script",downloadURL:"URL tải về bản cập nhật script",supportURL:"Trang hỗ trợ / b\xe1o lỗi",source:"Trang m\xe3 nguồn script",scriptUrl:"URL user script được tham chiếu bởi script đăng k\xfd",storageName:"T\xean v\xf9ng lưu trữ gi\xe1 trị script, d\xf9ng để chia sẻ c\xf9ng một v\xf9ng lưu trữ giữa nhiều script",tag:"Thẻ script, ph\xe2n t\xe1ch bằng dấu phẩy hoặc khoảng trắng",cloudCat:"Đ\xe1nh dấu script c\xf3 thể xuất th\xe0nh g\xf3i cloud script CloudCat",cloudServer:"Dịch vụ CloudCat cloud m\xe0 script sử dụng",exportValue:"Gi\xe1 trị lưu trữ script cần xuất khi xuất th\xe0nh cloud script",exportCookie:"Cookie cần xuất khi xuất th\xe0nh cloud script",crontab:`V\xed dụ crontab cho script chạy định kỳ (kh\xf4ng \xe1p dụng cho script tr\xean cloud)
* * * * * * Chạy mỗi gi\xe2y
* * * * * Chạy mỗi ph\xfat
0 */6 * * * Chạy 1 lần v\xe0o ph\xfat 0 mỗi 6 giờ
15 */6 * * * Chạy 1 lần v\xe0o ph\xfat 15 mỗi 6 giờ
* once * * * Chạy 1 lần mỗi giờ
* * once * * Chạy 1 lần mỗi ng\xe0y
* 10 once * * Chạy 1 lần mỗi ng\xe0y trong khoảng 10:00-10:59; nếu chạy l\xfac 10:04 th\xec h\xf4m đ\xf3 kh\xf4ng chạy lại trong 10:05-10:59
* 1,3,5 once * * Chạy 1 lần l\xfac 1:00, 3:00, 5:00 mỗi ng\xe0y; nếu chạy l\xfac 1:00 th\xec h\xf4m đ\xf3 kh\xf4ng chạy lại l\xfac 3:00 hoặc 5:00
* */4 once * * Kiểm tra v\xe0 chạy 1 lần mỗi 4 giờ; nếu chạy l\xfac 4:00 th\xec h\xf4m đ\xf3 kh\xf4ng chạy lại l\xfac 8:00, 12:00, 16:00, 20:00, 24:00
* 10-23 once * * Chạy 1 lần mỗi ng\xe0y trong khoảng 10:00-23:59; nếu chạy l\xfac 10:04 th\xec h\xf4m đ\xf3 kh\xf4ng chạy lại trong 10:05-23:59
* once 13 * * Chạy 1 lần mỗi giờ v\xe0o ng\xe0y 13 hằng th\xe1ng
* once(9-17) * * * Mỗi ng\xe0y từ 9 giờ đến 17 giờ, chạy 1 lần mỗi giờ
0,30 once * * * Mỗi giờ chạy 1 lần v\xe0o ph\xfat 0 hoặc 30, lần đầu k\xedch hoạt thắng, lần sau bị bỏ qua
* * once(9-18) * * Từ ng\xe0y 9 đến ng\xe0y 18 hằng th\xe1ng, mỗi ng\xe0y chạy 1 lần
* * * * once(1-5) Mỗi tuần chạy 1 lần, chỉ trong c\xe1c ng\xe0y thứ Hai đến thứ S\xe1u`.replace(/\n/g,"<br>")}},"ru-RU":{title:"Русский",thisIsAUserScript:"Пользовательский скрипт",undefinedPrompt:"Неопределённый промпт",quickfix:"Исправить проблему {0}",addEslintDisableNextLine:"Добавить комментарий eslint-disable-next-line",addEslintDisable:"Добавить комментарий eslint-disable",declareGlobal:"Объявить '{0}' как глобальную переменную (/* global */)",removeConnectWildcard:"Удалить wildcard @connect: {0}",replaceMatchTldWildcardWithInclude:"Заменить TLD wildcard @match на @include {0}",replaceIncludeWithMatch:"Заменить @include на @match {0}",grantConflict:"@grant none нельзя использовать вместе с GM API. Удалите none или все GM API.",grantValuePrompts:{none:"Не запрашивает специальные права GM API; скрипт работает ближе к обычному скрипту страницы.",unsafeWindow:"Доступ к собственному объекту window страницы для взаимодействия с нативными скриптами страницы.",GM_getValue:"Читает одно значение из постоянного хранилища скрипта.",GM_getValues:"Читает несколько значений из постоянного хранилища скрипта.",GM_setValue:"Записывает одно значение в постоянное хранилище скрипта.",GM_setValues:"Записывает несколько значений в постоянное хранилище скрипта.",GM_deleteValue:"Удаляет одно значение из постоянного хранилища скрипта.",GM_deleteValues:"Удаляет несколько значений из постоянного хранилища скрипта.",GM_listValues:"Перечисляет все ключи в постоянном хранилище скрипта.",GM_addValueChangeListener:"Отслеживает изменения значений в хранилище скрипта.",GM_removeValueChangeListener:"Удаляет слушатель изменений значений в хранилище скрипта.",GM_xmlhttpRequest:"Выполняет cross-origin сетевые запросы; целевые хосты обычно нужно разрешить через @connect.",GM_download:"Загружает файлы. Принимает URL и имя файла либо объект параметров с полями url, name, headers, saveAs и возвращает дескриптор с abort.",GM_openInTab:"Открывает новую вкладку с параметрами, например в фоне или на переднем плане.",GM_closeInTab:"Закрывает вкладку, открытую или управляемую скриптом.",GM_getTab:"Читает временные данные, связанные с текущей вкладкой.",GM_saveTab:"Сохраняет временные данные, связанные с текущей вкладкой.",GM_getTabs:"Читает все временные данные вкладок, сохраненные скриптом.",GM_notification:"Показывает уведомление браузера и обрабатывает события, например клик или закрытие.",GM_closeNotification:"Закрывает указанное уведомление скрипта.",GM_updateNotification:"Обновляет указанное уведомление скрипта.",GM_setClipboard:"Записывает данные в системный буфер обмена.",GM_registerMenuCommand:"Регистрирует команду меню скрипта.",GM_unregisterMenuCommand:"Отменяет регистрацию команды меню скрипта.",CAT_registerMenuInput:"API ScriptCat: регистрирует команду меню скрипта с полем ввода.",CAT_unregisterMenuInput:"API ScriptCat: отменяет регистрацию команды меню скрипта с полем ввода.",GM_addStyle:"Внедряет CSS-стили на страницу.",GM_addElement:"Создает и вставляет элемент на страницу.",GM_getResourceText:"Читает текстовое содержимое ресурса, объявленного через @resource.",GM_getResourceURL:"Получает URL ресурса, объявленного через @resource.",GM_cookie:"Доступ к Cookie API для чтения, записи или удаления cookie.",CAT_fetchBlob:"Внутренний API ScriptCat: читает доступный со стороны расширения ресурс и возвращает Blob.",CAT_fileStorage:"API ScriptCat: доступ к файловому хранилищу скрипта.",CAT_userConfig:"API ScriptCat: доступ к пользовательской конфигурации скрипта.",CAT_scriptLoaded:"API ScriptCat: ожидает полной загрузки скрипта в сценариях @early-start.","window.close":"Разрешает скрипту вызывать window.close().","window.focus":"Разрешает скрипту вызывать window.focus().","window.onurlchange":"Разрешает скрипту слушать события изменения URL."},prompt:{name:"Имя скрипта",namespace:"Пространство имён скрипта",copyright:"Информация об авторских правах скрипта",license:"Лицензия с открытым исходным кодом",version:"Версия скрипта",description:"Описание скрипта",icon:"Иконка скрипта",iconURL:"Иконка скрипта",defaulticon:"Иконка скрипта",icon64:"Иконка скрипта 64x64",icon64URL:"Иконка скрипта 64x64",grant:"Запрашиваемые специальные права доступа к API",author:"Автор скрипта","run-at":"Момент запуска скрипта<br>`document-start`: внедрить как можно раньше после совпадения URL<br>`document-end`: внедрить после загрузки DOM (изображения и др. могут ещё загружаться)<br>`document-idle`: внедрить после полной загрузки содержимого<br>`document-body`: внедрить только если на странице есть элемент body","run-in":"Контекст, в который внедряется скрипт",homepage:"Домашняя страница скрипта",homepageURL:"Домашняя страница скрипта",website:"Домашняя страница скрипта",background:"Фоновый скрипт",include:"Страницы, на которых скрипт выполняется (совпадение URL)",match:"Страницы, на которых скрипт выполняется (совпадение URL)",exclude:"Страницы, на которых скрипт НЕ выполняется (совпадение URL)",connect:"Сайты, к которым скрипт может обращаться",resource:"Подключаемые ресурсные файлы",require:"Подключаемые внешние JS-файлы","require-css":"Подключаемые внешние CSS-файлы",noframes:"Не запускать скрипт внутри `<frame>`",compatible:"Информация о совместимости, отображаемая на GreasyFork","inject-into":"Контекст внедрения скрипта<br>`content`: внедрить в контекст content<br>`page`: внедрить в контекст страницы (по умолчанию)<br>Примечание: SC не поддерживает `inject-into: auto`, когда контекст выбирается по CSP.","early-start":"Используется совместно с `run-at: document-start`. `early-start` позволяет выполнять скрипт раньше загрузки страницы, но может ухудшать производительность и ограничивать некоторые GM API. (Только в SC)",unwrap:"Позволяет пользовательскому скрипту обходить песочницу и напрямую внедряться и выполняться в нативной глобальной области видимости страницы. <br>Скрипт может напрямую получать доступ к реальным глобальным переменным страницы и изменять их, однако не сможет использовать привилегированные API пользовательских скриптов, такие как GM.*. <br>Обычно используется в сценариях, требующих глубокой интеграции с нативными скриптами страницы или при миграции с обычных скриптов страницы.",definition:"Особенность ScriptCat: URL файла `.d.ts`, используемого для автодополнения в редакторе",antifeature:`Связано с маркетплейсами скриптов: для нежелательных функций следует добавить это значение описания
referral-link: Этот скрипт изменяет или перенаправляет на реферальную ссылку автора
ads: Этот скрипт вставляет рекламу на посещаемые вами страницы
payment: Этот скрипт требует оплаты для нормального использования
miner: Этот скрипт содержит функции майнинга
membership: Этот скрипт требует регистрации членства для нормального использования
tracking: Этот скрипт отслеживает информацию о пользователе`.replace(/\n/g,"<br>"),updateURL:"URL для проверки обновлений скрипта",downloadURL:"URL для загрузки обновлений скрипта",supportURL:"Страница поддержки / отчёта об ошибках",source:"Страница с исходным кодом скрипта",scriptUrl:"URL пользовательского скрипта, на который ссылается скрипт подписки",storageName:"Имя хранилища значений скрипта для совместного использования одного хранилища несколькими скриптами",tag:"Теги скрипта, разделённые запятыми или пробелами",cloudCat:"Отмечает, что скрипт можно экспортировать в пакет облачного скрипта CloudCat",cloudServer:"Облачный сервис CloudCat, используемый скриптом",exportValue:"Значения хранилища скрипта для экспорта при экспорте как облачного скрипта",exportCookie:"Cookie для экспорта при экспорте как облачного скрипта",crontab:`Примеры crontab для планового запуска скриптов (не для облачных скриптов)
* * * * * * Запуск каждую секунду
* * * * * Запуск каждую минуту
0 */6 * * * Запуск раз в 6 часов в 00 минут
15 */6 * * * Запуск раз в 6 часов в 15 минут
* once * * * Запуск раз в час
* * once * * Запуск раз в день
* 10 once * * Запуск раз в день между 10:00-10:59; если выполнен в 10:04, в этот день не запустится снова между 10:05-10:59
* 1,3,5 once * * Запуск раз в день в 1:00, 3:00, 5:00; если выполнен в 1:00, в этот день не запустится в 3:00 и 5:00
* */4 once * * Проверка и запуск раз в 4 часа; если выполнен в 4:00, в этот день не запустится в 8:00, 12:00, 16:00, 20:00, 24:00
* 10-23 once * * Запуск раз в день между 10:00-23:59; если выполнен в 10:04, в этот день не запустится снова между 10:05-23:59
* once 13 * * Запуск каждый час в течение 13-го числа месяца
* once(9-17) * * * Каждый день с 9 до 17 часов, запуск раз в час
0,30 once * * * Раз в час в минуту 0 или 30, первое срабатывание побеждает, второе пропускается
* * once(9-18) * * С 9 по 18 число каждого месяца, запуск раз в день
* * * * once(1-5) Раз в неделю, только с понедельника по пятницу`.replace(/\n/g,"<br>")}}};var u=r(41994),d=r(87609);let h=(0,u.yX)(),p=s.EO.getLanguage(),g=e=>{i=Object.fromEntries(Object.entries((n=l[e]).prompt).map(([e,t])=>[e.toLowerCase(),t]))};g("en-US");let m=e=>{let t=`${e||""}`;g(Object.hasOwn(l,t)&&t||"en-US")};p.then(e=>m(e)),s.EO.addListener("language",e=>{m(e)});class f{static sendLinterMessage(e){h.promise.then(t=>{t.postMessage(e)})}static hookAddListener(e,t){h.promise.then(r=>{r.myLinterHook.addListener(e,t)})}static hookRemoveListener(e,t){h.promise.then(r=>{r.myLinterHook.removeListener(e,t)})}static hookEmit(e,t){h.promise.then(r=>{r.myLinterHook.emit(e,t)})}}let b=!1,y="ScriptCat",w="scriptcat/align-metadata-attributes",v="scriptcat/replace-match-tld-wildcard-with-include",C="quickfix",S=()=>{},x=/\/\/[ \t]*@(\S+)[ \t]*(.*)$/,M=/^(\s*\/\/[ \t]*@)(\S+)([ \t]*)(.*)$/,k=/^(\s*\/\/[ \t]*@)(connect|match|include)([ \t]+)(\S+)(.*)$/i,_=/^(\s*\/\/[ \t]*@)(\S+)([ \t]+)(.*)$/,L=/^\s*\/\/[ \t]*@/,T=/^\s*\/\/[ \t]*==UserScript==[ \t]*$/,A=/^\s*\/\/[ \t]*==\/UserScript==[ \t]*$/,j=/^(\*|[-a-z]+|http\*):\/\/([^/]+)(\/.*)?$/i,G=/^[^']*'([^']+)'[^']*$/,U=e=>e.code?"string"==typeof e.code?e.code:e.code.value:"",E=e=>/^\S+/.exec(e)?.[0]||"",R=(e,t,r,n,i)=>({title:t,diagnostics:r,kind:C,edit:{edits:[{resource:e.uri,textEdit:n,versionId:void 0}]},isPreferred:i}),I=e=>{if(!e)return!1;try{return e=e.toLowerCase(),new URL(`https://${e}.com/path`).origin===`https://${e}.com`}catch{return!1}},P=(e,t,r,n)=>({code:e,title:t.replace("{0}",r),text:n}),D=(e,t)=>{let r=7-t.length;if(r<=0)return e;let n=Math.max(1,e.length-r);return e.slice(0,n)},N=e=>e.split(".").map(e=>e.includes("*")?"*":e).join("."),$=e=>{let t=(e=>{if(e.length<6||!e.includes("@"))return null;let t=k.exec(e);if(!t)return null;let[,r,n,i,s,o]=t;return{prefix:r,tag:n,normalizedTag:n.toLowerCase(),spacing:i,value:s,suffix:o}})(e);if(!t)return[];switch(t.normalizedTag){case"connect":return(({prefix:e,tag:t,spacing:r,value:i,suffix:s})=>{if(!i.startsWith("*.")||i.includes("**"))return[];let o=i.slice(2);return/\.\w{2,}$/.test(o)&&I(o)?[P("scriptcat/remove-connect-wildcard",n.removeConnectWildcard,o,`${e}${t}${r}${o}${s}`)]:[]})(t);case"match":return(({prefix:e,normalizedTag:t,spacing:r,value:i,suffix:s})=>{if(!i||i.startsWith("/"))return[];let o=j.exec(i);if(!o||!o[2])return[];let a=o[2];if(!N(a).endsWith(".*")||!a.includes(".")||a.includes("**")||a.includes("\\"))return[];let c=a.slice(0,a.lastIndexOf("."));if(!I(c.replace(/\*/g,"x")))return[];let l=D(r,t),u=`${o[1]}://${c}.tld${o[3]||""}`,d=n.replaceMatchTldWildcardWithInclude,h=[];return a.endsWith(".*")&&h.push(P(v,d,u,`${e}include${l}${u}${s}`)),h.push(P(v,d,i,`${e}include${l}${i}${s}`)),h})(t);case"include":return(({prefix:e,normalizedTag:t,spacing:r,value:i,suffix:s})=>{let o=j.exec(i),a=o?.[2],c=a?N(a):"";if(!o||!a||c.endsWith(".*")||a.includes("**")||a.endsWith(".tld"))return[];if(I(c.replace(/\*/g,"x"))){let o=D(r,t);return[P("scriptcat/replace-include-with-match",n.replaceIncludeWithMatch,i,`${e}match  ${o}${i}${s}`)]}return[]})(t);default:return[]}},O=(e,t)=>{let r=_.exec(t);if(!r)return null;let[,n,i,s,o]=r;return{lineNumber:e,lineText:t,prefix:n,tag:i,spacing:s,value:o,valueColumn:n.length+i.length+s.length}},V=e=>{let t=[],r=e.getLineCount(),n=null,i=e=>{n&&(n.endLineNumber=e,t.push(n),n=null)};for(let t=1;t<=r;t+=1){let r=e.getLineContent(t);if(T.test(r)){i(t-1),n={startLineNumber:t,endLineNumber:t,lines:[]};continue}if(!n)continue;let s=O(t,r);s&&n.lines.push(s),A.test(r)&&i(t)}return i(r),t},z=e=>{if(e.lines.length<2)return!0;let t=e.lines[0].valueColumn;return e.lines.every(e=>e.valueColumn===t)},W=e=>L.test(e)||T.test(e)||A.test(e),B=(e,t)=>/^\s*\/\//.test(e)||t.rangeLength>0&&t.range.startColumn<=12,H=e=>{if("javascript"!==e.getLanguageId())return void a.EN.setModelMarkers(e,y,[]);let t=V(e),r=[];for(let i of(r.push(...(e=>{let t=[];for(let r of e){let e=[],i=!1,s=!1;for(let t of r.lines){if("grant"!==t.tag.toLowerCase())continue;let r=E(t.value);r&&(e.push({line:t,grantValue:r}),i||="none"===r,s||=r.startsWith("GM"))}if(i&&s)for(let{line:r,grantValue:i}of e)("none"===i||i.startsWith("GM"))&&t.push({severity:a.cj.Warning,message:n.grantConflict,source:y,code:"scriptcat/grant-none-conflict",startLineNumber:r.lineNumber,startColumn:1,endLineNumber:r.lineNumber,endColumn:r.lineText.length+1})}return t})(t)),t))z(i)||r.push({severity:a.cj.Warning,message:n.quickfix.replace("{0}",w),source:y,code:w,startLineNumber:i.startLineNumber,startColumn:1,endLineNumber:i.endLineNumber,endColumn:e.getLineContent(i.endLineNumber).length+1});for(let e of t)for(let t of e.lines){let e=$(t.lineText);0!==e.length&&r.push({severity:a.cj.Warning,message:e[0].title,source:y,code:e[0].code,startLineNumber:t.lineNumber,startColumn:1,endLineNumber:t.lineNumber,endColumn:t.lineText.length+1})}a.EN.setModelMarkers(e,y,r)};function F(){let e;if(b)return;b=!0;let t=window.MonacoEnvironment;if(t?.myLinterWorker)t.eslintFixMap??=new Map,t.eslintFixMap,h.resolve(t.myLinterWorker);else{let e=new Worker("/src/linter.worker.js");e.myLinterHook=new o.A,e.onmessage=e=>{f.hookEmit("message",e.data)},window.MonacoEnvironment={...t,getWorkerUrl:(e,t)=>"typescript"===t||"javascript"===t?"/src/ts.worker.js":"/src/editor.worker.js",myLinterWorker:e,eslintFixMap:new Map},h.resolve(e)}e=e=>{H(e),e.onDidChangeContent(t=>{"javascript"===e.getLanguageId()&&((e,t)=>{if(t.isFlush||t.isEolChange)return!0;for(let r of t.changes){if(r.range.startLineNumber!==r.range.endLineNumber||r.text.includes(`
`)||r.text.includes("@")||r.text.includes("UserScript"))return!0;let t=e.getLineContent(r.range.startLineNumber);if(W(t)||B(t,r))return!0}return!1})(e,t)&&H(e)}),e.onDidChangeLanguage(()=>{H(e)})},a.EN.getModels().forEach(e),a.EN.onDidCreateModel(e),a.eo.registerHoverProvider("javascript",{provideHover:(e,t)=>{let r=e.getLineContent(t.lineNumber),s=((e,t)=>{let r=M.exec(e);if(!r)return null;let[,i,s,o,a]=r;if("grant"!==s.toLowerCase())return null;let c=/^\S+/.exec(a);if(!c)return null;let l=i.length+s.length+o.length+1,u=l+c[0].length;if(t<l||t>u)return null;let d=c[0],h=n.grantValuePrompts[d]??n.grantValuePrompts[(e=>{switch(e){case"GM.xmlHttpRequest":return"GM_xmlhttpRequest";case"GM.cookie":return"GM_cookie";default:return e.startsWith("GM.")?e.replace("GM.","GM_"):e}})(d)];return h?`\`${d}\`<br>${h}`:null})(r,t.column);if(s)return{contents:[{value:s,supportHtml:!0}]};let o=x.exec(r);return o?{contents:[{value:i[o[1].toLowerCase()]||n.undefinedPrompt,supportHtml:!0}]}:/==UserScript==/.test(r)?{contents:[{value:n.thisIsAUserScript}]}:null}}),a.eo.registerCodeActionProvider("javascript",{provideCodeActions:(e,t,r)=>{var i,s;let o,a=window.MonacoEnvironment?.eslintFixMap,l=e.getLineContent(t.startLineNumber);return{actions:[...(i=t.startLineNumber,s=r.markers,0===(o=$(l)).length?[]:o.map((t,r)=>{let n,o,a,c;return n=t.title,o=s.filter(e=>e.source===y&&e.startLineNumber===i&&U(e)===t.code),a=t.text,c=0===r,R(e,n,o,{range:{startLineNumber:i,startColumn:1,endLineNumber:i,endColumn:l.length+1},text:a},c)})),...((e,t,r)=>{let i,s,o=r.filter(e=>e.source===y&&U(e)===w&&e.startLineNumber<=t&&t<=e.endLineNumber);if(0===o.length)return[];let a=V(e).find(e=>e.startLineNumber<=t&&t<=e.endLineNumber&&!z(e));return a?[(i=n.quickfix.replace("{0}",w),s=[((e,t)=>{let r=Math.max(...t.lines.map(e=>e.prefix.length+e.tag.length+1)),n=new Map(t.lines.map(e=>{let t=" ".repeat(Math.max(1,r-e.prefix.length-e.tag.length));return[e.lineNumber,`${e.prefix}${e.tag}${t}${e.value}`]})),i=[];for(let r=t.startLineNumber;r<=t.endLineNumber;r+=1)i.push(n.get(r)??e.getLineContent(r));return{range:{startLineNumber:t.startLineNumber,startColumn:1,endLineNumber:t.endLineNumber,endColumn:e.getLineContent(t.endLineNumber).length+1},text:i.join(`
`)}})(e,a)],{title:i,diagnostics:o,kind:C,edit:{edits:s.map(t=>({resource:e.uri,textEdit:t,versionId:void 0}))},isPreferred:!0})]:[]})(e,t.startLineNumber,r.markers),...r.markers.flatMap(t=>((e,t,r)=>{if("ESLint"!==t.source)return[];let i=U(t);if(!i)return[];let s=[],o=r?.get((0,d.$u)(e,i,t));o&&s.push(R(e,n.quickfix.replace("{0}",i),[t],{range:o.range,text:o.text},!0));let a=!0;switch(i){case"no-undef":{let r=G.exec(t.message)?.[1]||null;r&&s.push(R(e,n.declareGlobal.replace("{0}",r),[t],((e,t)=>{let{insertLine:r,globalLine:n}=(0,c.IK)(e);if(null==n)return{range:{startLineNumber:r,startColumn:1,endLineNumber:r,endColumn:1},text:`/* global ${t} */
`};let i=e.getLineContent(n);return{range:{startLineNumber:n,startColumn:1,endLineNumber:n,endColumn:i.length+1},text:(0,c.Gh)(i,t)}})(e,r),!1));break}case"userscripts/align-attributes":case"userscripts/better-use-match":case"userscripts/no-invalid-headers":a=!1}return a&&s.push(R(e,n.addEslintDisableNextLine,[t],{range:{startLineNumber:t.startLineNumber,endLineNumber:t.startLineNumber,startColumn:1,endColumn:1},text:`// eslint-disable-next-line ${i}
`},!0)),s.push(R(e,n.addEslintDisable,[t],{range:{startLineNumber:1,startColumn:1,endLineNumber:1,endColumn:1},text:`/* eslint-disable ${i} */
`},!0)),s})(e,t,a))],dispose:S}}},{providedCodeActionKinds:["quickfix"]}),Promise.all([s.EO.getEditorConfig(),s.EO.getEditorTypeDefinition()]).then(([e,t])=>{let r=JSON.parse(e);a.eo.typescript.javascriptDefaults.setCompilerOptions({allowNonTsExtensions:!0,...r}),a.eo.typescript.javascriptDefaults.addExtraLib(t,"scriptcat.d.ts")})}},96082(e,t,r){"use strict";r.d(t,{Gh:()=>i,IK:()=>n});let n=e=>{let t=e.getLineCount(),r=1,n=null,i=1;for(;i<=t;){let s=e.getLineContent(i).trim();if(""===s||s.startsWith("//")){i+=1;continue}if(s.startsWith("/*")){for(/^\/\*\s*global\b/.test(s)&&(n=i);i<=t&&!e.getLineContent(i).includes("*/");)i+=1;i+=1;continue}r=i;break}return r>t&&(r=t+1),{insertLine:r,globalLine:n}},i=(e,t)=>{if(RegExp("(?:^|[\\s,]|global\\s+)"+t.replace(/[.*+?^${}()|[\]\\]/g,"\\$&")+"(?=[\\s,]|\\*/|$)").test(e))return e;let r=e.lastIndexOf("*/");if(-1===r)return e+", "+t;let n=e.slice(0,r).trimEnd(),i=e.slice(r),s=!/global\s*$/.test(n)&&!/[, ]$/.test(n);return n+(s?", ":" ")+t+" "+i}},96940(e,t,r){"use strict";if(r.d(t,{SU:()=>m,jR:()=>h,jo:()=>g}),!/^(3295|5357|5788)$/.test(r.j))var n=r(11104);if(!/^(3295|5357|5788)$/.test(r.j))var i=r(50441);if(6905==r.j)var s=r(41329);if(!/^(3295|5357|5788)$/.test(r.j))var o=r(19883);if(!/^(3295|5357|5788)$/.test(r.j))var a=r(22124);if(!/^(3295|5357|5788)$/.test(r.j))var c=r(55974);if(!/^(3295|5357|5788)$/.test(r.j))var l=r(94718);let u=/\/\/[ \t]*==User(Script|Subscribe)==([\s\S]+?)\/\/[ \t]*==\/User\1==/m,d=/\/\/[ \t]*@(\S+)[ \t]*(.*)$/gm;function h(e){let t,r,n=!1;if(!(r=u.exec(e)))return null;n="Subscribe"===r[1],t=r[2];let i={};for(d.lastIndex=0;null!==(r=d.exec(t));){let e=r[1].toLowerCase(),t=r[2]?.trim()??"";(i[e]||(i[e]=[])).push(t)}return!i.name||Object.keys(i).length<3?null:(i.namespace||(i.namespace=[""]),n&&(i.usersubscribe=[]),i)}async function p(e,t){let r=await fetch(e,{signal:t,headers:{"Cache-Control":"no-cache"}});if(200!==r.status)throw Error("fetch script info failed");if(r.headers.get("content-type")?.includes("text/html"))throw Error("url is html");return await (0,l.mj)(r,r.headers.get("content-type"))}async function g(e,t,r,s=!1,l,u){let d,m;l=l??new i.g0;let f=function(e,t,r){let s=h(e);if(!s)throw Error((0,c.t)("error_metadata_invalid"));if(!s.name?.[0])throw Error((0,c.t)("error_script_name_required"));if(void 0===s.namespace)throw Error((0,c.t)("error_script_namespace_required"));let l=i.$Q;if(void 0!==s.crontab){l=i.Fp;try{(0,o.xG)(s.crontab[0])}catch{throw Error((0,c.t)("error_cron_invalid",{expr:s.crontab[0]}))}}else void 0!==s.background&&(l=i.OY);let u="",d="",p=t;s.updateurl&&s.downloadurl?([d]=s.updateurl,[p]=s.downloadurl):d=t.replace("user.js","meta.js"),(t.startsWith("http://")||t.startsWith("https://"))&&(u=new URL(t).hostname);let g=r||(0,n.g)(),m=(0,a.B)(e),f=Date.now();return{uuid:g,name:s.name[0],author:s.author&&s.author[0],namespace:s.namespace[0],originDomain:u,origin:t,checkUpdate:!0,checkUpdateUrl:d,downloadUrl:p,config:m,metadata:s,selfMetadata:{},sort:-1,type:l,status:i.Ey,runStatus:i.Pk,createtime:f,updatetime:f,checktime:f}}(e,t,r);if(r&&(d=await l.get(r)),d||r&&!s||(d=await l.findByNameAndNamespace(f.name,f.namespace)),!d&&u?.byWebRequest){let e=await l.searchExistingScript(f);if(1===e.length){let t=e[0]?.checkUpdateUrl;if(t)try{let r=await p(t),n=r?h(r):null;n&&n.name[0]===f.name&&(n.namespace?.[0]||"")===f.namespace&&(d=e[0])}catch{}}}let b=e=>e?.grant?.includes("none")&&e?.grant?.some(e=>e.startsWith("GM")),y=e=>{if(e){for(let t of Object.values(e))if(t&&new Set(t).size!==t.length)return!0}};if(u?.byEditor&&b(f.metadata)&&(!d||!b(d.metadata)))throw Error((0,c.t)("error_grant_conflict"));if(u?.byEditor&&y(f.metadata)&&(!d||!y(d.metadata)))throw Error((0,c.t)("error_metadata_line_duplicated"));if(d){if(d.type===i.$Q&&f.type!==i.$Q||f.type===i.$Q&&d.type!==i.$Q)throw Error((0,c.t)("error_script_type_mismatch"));let e=await new i.h8().get(d.uuid);if(!e)throw Error((0,c.t)("error_old_script_code_missing"));m=e;let{uuid:t,createtime:r,lastruntime:n,error:s,sort:o,selfMetadata:a,subscribeUrl:l,checkUpdate:u,status:h}=d;Object.assign(f,{uuid:t,createtime:r,lastruntime:n,error:s,sort:o,selfMetadata:a||{},subscribeUrl:l,checkUpdate:u,status:h})}else f.type===i.$Q&&(f.status=i.fn),f.checktime=Date.now();return{script:f,oldScript:d,oldScriptCode:m?.code}}async function m(e,t){let r=new s.T,n=h(e);if(!n)throw Error((0,c.t)("error_metadata_invalid"));if(void 0===n.name)throw Error((0,c.t)("error_subscribe_name_required"));let i=Date.now(),o={url:t,name:n.name[0],code:e,author:n.author&&n.author[0]||"",scripts:{},metadata:n,status:s.k.enable,createtime:i,updatetime:i,checktime:i},a=await r.get(t);if(a){let{url:e,scripts:t,createtime:r,status:n}=a;Object.assign(o,{url:e,scripts:t,createtime:r,status:n})}return{subscribe:o,oldSubscribe:a}}},35162(e,t,r){"use strict";function n(e){let t,r=e.match(/\/\/\s*==SkillScript==([\s\S]*?)\/\/\s*==\/SkillScript==/);if(!r)return null;let n=r[1].split(`
`),i="",s="",o=[],a=[],c=[];for(let e of n){let r=e.replace(/^\/\/\s*/,"").trim();if(!r.startsWith("@"))continue;let n=r.match(/^@(\w+)\s*(.*)/);if(!n)continue;let[,l,u]=n,d=u.trim();switch(l){case"name":i=d;break;case"description":s=d;break;case"param":{let e=function(e){let t,r=e.match(/^(\w+)\s+(string|number|boolean)(\[[^\]]*\])?\s*(.*)/);if(!r)return null;let[,n,i,s,o]=r;if(s){let e=s.slice(1,-1).trim();e&&(t=e.split(",").map(e=>e.trim()))}let a=!1,c=o.trim();return c.startsWith("[required]")&&(a=!0,c=c.slice(10).trim()),{name:n,type:i,required:a,description:c,...t?{enum:t}:{}}}(d);e&&o.push(e)}break;case"grant":d&&a.push(d);break;case"require":d&&c.push(d);break;case"timeout":{let e=Number(d);Number.isFinite(e)&&e>0&&(t=e)}}}return i?{name:i,description:s,params:o,grants:a,requires:c,...void 0!==t?{timeout:t}:{}}:null}r.d(t,{r:()=>n})},41994(e,t,r){"use strict";function n(e,t){return Math.floor(Math.random()*(t-e+1))+e}function i(){return`-${Date.now().toString(36)}.${n(8e11,2e12).toString(36)}`}r.d(t,{B$:()=>g,Cb:()=>k,Im:()=>n,L4:()=>p,Sk:()=>w,Z5:()=>i,_x:()=>a,bw:()=>l,dZ:()=>m,fY:()=>M,fx:()=>f,gm:()=>o,hy:()=>S,i:()=>v,mt:()=>c,my:()=>b,qr:()=>_,sn:()=>A,uR:()=>d,v6:()=>T,wI:()=>C,xM:()=>y,yX:()=>s,yy:()=>h,z3:()=>L,zr:()=>x});let s=()=>{let e,t;return{promise:new Promise((r,n)=>{e=r,t=n}),resolve:e,reject:t}};function o(){return"u">typeof mozInnerScreenX||"function"==typeof navigator.mozGetUserMedia}function a(e){switch(typeof e){case"string":case"number":case"boolean":case"object":return typeof e;default:return"unknown"}}function c(e){if(""===e)return;let t=e[0],r=e.substring(1);switch(t){case"b":return"true"===r;case"n":return parseFloat(r);case"o":try{return JSON.parse(r)}catch{return e}case"s":return r;default:return e}}async function l(){let[e]=await chrome.tabs.query({active:!0,lastFocusedWindow:!0});if(!e?.discarded)return e}async function u(e){return await chrome.tabs.get(e).catch(()=>void 0)}async function d(e,t){let r=await (t?u(t):l()),n={url:e};r&&(r.id>=0&&(n.openerTabId=r.id,r.windowId>=0&&(n.windowId=r.windowId)),n.index=r.index+1);try{return await chrome.tabs.create(n)}catch(e){console.error("Error opening tab:",e)}delete n.openerTabId,delete n.windowId;try{return await chrome.tabs.create(n)}catch(e){console.error("Retry opeing tab error:",e)}}function h(e){return new Promise(t=>{setTimeout(t,e)})}function p(e){let t=e.metadata?.storagename;return t?t[0]:e.uuid}async function g(){if(chrome.extension.inIncognitoContext)return!0;try{if(chrome.userScripts,"function"!=typeof chrome.userScripts?.getScripts)return!1;let e=await chrome.userScripts.getScripts({ids:["scriptcat-content","scriptcat-inject"]});if(!e||"object"!=typeof e||"number"!=typeof e.length)return!1;if(e[0]?.id)return!0;{let e=`undefined-id-${Date.now()}`;return await chrome.userScripts.register([{id:e,js:[{code:"void 0;"}],matches:["https://not-found.scriptcat.org/"],world:"USER_SCRIPT"}]),await chrome.userScripts.unregister({ids:[e]}),!0}}catch(e){return console.error("checkUserScriptsAvailable error:",e),!1}}let m=5788==r.j?{Edge:2,Chrome:1,noUserScriptsAPI:64,guardedByDeveloperMode:128,guardedByAllowScript:256,Mouse:1,Touch:2}:null;function f(){let e={firefox:0,webkit:0,chrome:0,unknown:0,chromeVersion:0,device:0};if(o())e.firefox=1;else if("object"==typeof webkitIndexedDB)e.webkit=1;else if("function"==typeof requestAnimationFrame?"function"==typeof webkitRequestAnimationFrame:"function"==typeof BackgroundFetchRecord){let t="object"==typeof chrome.runtime.UserSubscriptionState||navigator.userAgent.includes("Edg/"),r=function(){try{return Number(navigator.userAgent.match(/(Chrome|Chromium)\/([0-9]+)/)?.[2])}catch(e){return console.error("Error getting browser version:",e),0}}();e.chrome|=t?m.Edge:m.Chrome,r<120?e.chrome|=m.noUserScriptsAPI:(t?r<144:r<138)?e.chrome|=m.guardedByDeveloperMode:e.chrome|=m.guardedByAllowScript,e.chromeVersion=r}else e.unknown=1;return e.device|="function"!=typeof matchMedia||matchMedia("(hover: none)").matches?0:m.Mouse,e.device|=navigator.maxTouchPoints>0?m.Touch:0,e}let b=async e=>{let t=chrome.runtime.getManifest();if(t.optional_permissions?.includes(e))try{return await chrome.permissions.contains({permissions:[e]})}catch{}else if(t.permissions?.includes(e))return!0;return null},y=(e,t)=>{if("function"!=typeof URL?.createObjectURL){if(!t)throw Error("URL.createObjectURL is not supported");return t(e)}{let t=URL.createObjectURL(e.blob);return e.persistence||setTimeout(()=>{URL.revokeObjectURL(t)},6e4),t}};function w(e){return new Promise(t=>{let r=new FileReader;r.onloadend=function(){t(this.result)},r.readAsDataURL(e)})}function v(e){let t=e.split(",")[0].split(":")[1].split(";")[0],r=atob(e.split(",")[1]),n=new Uint8Array(new ArrayBuffer(r.length));for(let e=0;e<r.length;e+=1)n[e]=r.charCodeAt(e);return new Blob([n],{type:t})}function C(e){return btoa(encodeURIComponent(e).replace(/%([0-9A-F]{2})/g,(e,t)=>String.fromCharCode(parseInt(`0x${t}`,16))))}function S(e){let t=e.indexOf("==UserScript=="),r=e.indexOf("==/UserScript==");return -1===t||-1===r?null:`// ${e.substring(t,r+15)}`}function x(e){let t=e.indexOf("==UserConfig=="),r=e.indexOf("==/UserConfig==");return -1===t||-1===r?null:`/* ${e.substring(t,r+15)} */`}let M=e=>e?e.split(`
`).map(e=>e.trim()).filter(e=>e):[];function k(e){return e.replace(/^[a-z]|_([a-z])/g,(e,t=e)=>t.toUpperCase())}let _=e=>{let t=chrome.runtime?.getURL?chrome.runtime.getURL(`/${encodeURI(e)}`):encodeURI(e);return`
//# sourceURL=${t}`},L=(e,t=2)=>{if(0===e)return"0 B";let r=Math.floor(Math.log(e)/Math.log(1024)),n=e/Math.pow(1024,r);return`${n.toFixed(t)} ${["B","KB","MB","GB","TB"][r]}`},T=e=>{if(!e)return"";let t="";return e.split(`
`).forEach(e=>{let r=e.indexOf(":");if(r>0){let n=e.substring(0,r),i=e.substring(r+1).trim();t+=`${n}:${i}\r
`}}),t.substring(0,t.length-2)},A=e=>{let t=new Date(Date.UTC(e.getFullYear(),e.getMonth(),e.getDate()));t.setUTCDate(t.getUTCDate()+4-(t.getUTCDay()||7));let r=new Date(Date.UTC(t.getUTCFullYear(),0,1));return Math.ceil(((t.getTime()-r.getTime())/864e5+1)/7)}},11104(e,t,r){"use strict";r.d(t,{g:()=>i});var n=r(73207);let i="function"==typeof crypto.randomUUID?crypto.randomUUID.bind(crypto):n.A},22124(e,t,r){"use strict";r.d(t,{B:()=>i});var n=r(98284);function i(e){let t=/\/\*\s*==UserConfig==([\s\S]+?)\s*==\/UserConfig==\s*\*\//m.exec(e);if(!t)return;let r=t[1].trim().split(/[-]{3,}/),i=Object.create(null),s=new Set;for(let e of r){let t=(0,n.qg)(e);if(t&&"object"==typeof t)for(let[e,r]of Object.entries(t)){if(Reflect.has(Object.prototype,e))throw Error(`UserConfig key "${e}" is not valid.`);if(!r||"object"!=typeof r)throw Error(`UserConfig group "${e}" is not a valid object.`);i[e]=r,"#options"!==e&&(s.add(e),Object.keys(i[e]||{}).forEach((t,r)=>{let n=i[e];n[t]&&"object"==typeof n[t]&&(n[t].index=n[t].index||r)}))}}return i["#options"]={sort:Array.from(s)},i}},8330(e){"use strict";e.exports={rE:"1.4.0"}}}]);