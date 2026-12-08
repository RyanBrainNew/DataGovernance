package cn.iocoder.yudao.module.checkup.controller.admin.report;

import cn.iocoder.yudao.framework.common.exception.ServiceException;
import cn.iocoder.yudao.framework.common.pojo.CommonResult;
import cn.iocoder.yudao.module.checkup.service.CheckupServiceClient;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.annotation.Resource;
import org.springframework.http.ContentDisposition;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.util.StringUtils;
import org.springframework.web.bind.annotation.*;

import java.nio.charset.StandardCharsets;

import static cn.iocoder.yudao.framework.common.pojo.CommonResult.success;

@Tag(name = "管理后台 - 执行报告")
@RestController
@RequestMapping("/checkup/report")
public class CheckupReportController {

    @Resource
    private CheckupServiceClient checkupServiceClient;

    @PostMapping("/generate")
    @Operation(summary = "生成执行报告")
    @PreAuthorize("@ss.hasPermission('checkup:report:generate')")
    public CommonResult<JsonNode> generate(@RequestBody ObjectNode body) {
        String projectId = required(body, "project_id");
        String scanId = body.path("scan_id").asText("");
        return success(checkupServiceClient.generateReport(projectId, scanId));
    }

    @PostMapping("/retry")
    @Operation(summary = "重试失败的报告生成")
    @PreAuthorize("@ss.hasPermission('checkup:report:generate')")
    public CommonResult<JsonNode> retry(@RequestBody ObjectNode body) {
        String projectId = required(body, "project_id");
        String reportId = required(body, "report_id");
        return success(checkupServiceClient.retryReport(projectId, reportId));
    }

    @GetMapping("/list")
    @Operation(summary = "获得报告列表")
    @PreAuthorize("@ss.hasPermission('checkup:report:query')")
    public CommonResult<JsonNode> list(
            @RequestParam("projectId") String projectId,
            @RequestParam(value = "limit", defaultValue = "50") Integer limit) {
        return success(checkupServiceClient.listReports(projectId, limit));
    }

    @GetMapping("/get")
    @Operation(summary = "获得报告详情")
    @PreAuthorize("@ss.hasPermission('checkup:report:query')")
    public CommonResult<JsonNode> get(
            @RequestParam("projectId") String projectId,
            @RequestParam("id") String id) {
        return success(checkupServiceClient.getReport(projectId, id));
    }

    @GetMapping("/html")
    @Operation(summary = "预览报告 HTML")
    @PreAuthorize("@ss.hasPermission('checkup:report:query')")
    public ResponseEntity<String> html(
            @RequestParam("projectId") String projectId,
            @RequestParam("id") String id) {
        return ResponseEntity.ok()
                .contentType(MediaType.TEXT_HTML)
                .body(checkupServiceClient.getReportHtml(projectId, id));
    }

    @GetMapping("/pdf")
    @Operation(summary = "下载报告 PDF")
    @PreAuthorize("@ss.hasPermission('checkup:report:download')")
    public ResponseEntity<byte[]> pdf(
            @RequestParam("projectId") String projectId,
            @RequestParam("id") String id) {
        byte[] bytes = checkupServiceClient.getReportPdf(projectId, id);
        return ResponseEntity.ok()
                .contentType(MediaType.APPLICATION_PDF)
                .header(
                        HttpHeaders.CONTENT_DISPOSITION,
                        ContentDisposition.attachment()
                                .filename(id + ".pdf", StandardCharsets.UTF_8)
                                .build()
                                .toString()
                )
                .body(bytes);
    }

    @PostMapping("/delivery")
    @Operation(summary = "创建或获取客户只读交付链接")
    @PreAuthorize("@ss.hasPermission('checkup:report:delivery')")
    public CommonResult<JsonNode> createDelivery(@RequestBody ObjectNode body) {
        String projectId = required(body, "project_id");
        String reportId = required(body, "report_id");
        return success(checkupServiceClient.createDelivery(projectId, reportId));
    }

    @GetMapping("/delivery")
    @Operation(summary = "获得客户交付确认状态")
    @PreAuthorize("@ss.hasPermission('checkup:report:query')")
    public CommonResult<JsonNode> getDelivery(
            @RequestParam("projectId") String projectId,
            @RequestParam("reportId") String reportId) {
        return success(checkupServiceClient.getDelivery(projectId, reportId));
    }

    @PostMapping("/delivery/confirm")
    @Operation(summary = "工作台内代客户确认交付")
    @PreAuthorize("@ss.hasPermission('checkup:report:delivery')")
    public CommonResult<JsonNode> confirmDelivery(@RequestBody ObjectNode body) {
        String token = required(body, "token");
        ObjectNode payload = body.deepCopy();
        payload.remove("token");
        return success(checkupServiceClient.confirmDelivery(token, payload));
    }

    private String required(ObjectNode body, String field) {
        String value = body.path(field).asText(null);
        if (!StringUtils.hasText(value)) {
            throw new ServiceException(400, "缺少参数：" + field);
        }
        return value;
    }
}
